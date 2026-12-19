// Loopback-only HTTP/1.1 bridge for Docker Desktop. Bound connections that
// cross the VM boundary even when clients discard idle sockets aggressively.
import http from "node:http";
const port = Number(process.env.ATHENA_PUBLIC_PORT || 8765);
const upstream = Number(process.env.ATHENA_PORT || 18765);
if (
  ![port, upstream].every(
    (n) => Number.isInteger(n) && n >= 1024 && n <= 65535,
  ) ||
  port === upstream
)
  throw Error("Choose two different unprivileged local ports");
const agent = new http.Agent({
  keepAlive: true,
  maxSockets: 20,
  maxFreeSockets: 20,
  maxTotalSockets: 20,
  scheduling: "lifo",
  timeout: 0,
});
const count = {
  accepted: 0,
  connections: 0,
  requests: 0,
  responses: 0,
  upstreamErrors: 0,
  rejected: 0,
  active: 0,
  peak: 0,
};
const sockets = new WeakSet();
const server = http.createServer(
  { headersTimeout: 10000, requestTimeout: 30000, keepAliveTimeout: 15000 },
  (req, res) => {
    const fail = (status, message) => {
      if (res.destroyed || res.writableEnded) return;
      if (res.headersSent) {
        res.destroy();
        return;
      }
      res.writeHead(status, {
        "content-type": "application/json",
        connection: "close",
      });
      res.end(JSON.stringify({ detail: message }));
    };
    if (
      !/^(localhost|127\.0\.0\.1)(:\d+)?$/.test(req.headers.host || "") ||
      !req.url.startsWith("/") ||
      req.url.startsWith("//")
    )
      return fail(400, "Local requests only");
    if (!["GET", "HEAD", "POST", "OPTIONS"].includes(req.method))
      return fail(405, "Unsupported method");
    if (count.active >= 80) {
      count.rejected++;
      return fail(503, "The local queue is full");
    }
    count.requests++;
    count.active++;
    count.peak = Math.max(count.active, count.peak);
    const headers = { host: "127.0.0.1:" + upstream };
    for (const key of [
      "accept",
      "content-type",
      "x-athena",
      "x-workspace-key",
      "content-length",
      "if-none-match",
      "if-modified-since",
      "range",
      "if-range",
    ]) {
      if (req.headers[key] !== undefined) headers[key] = req.headers[key];
    }
    const out = http.request(
      {
        host: "127.0.0.1",
        port: upstream,
        agent,
        method: req.method,
        path: req.url,
        headers,
      },
      (back) => {
        const clean = { ...back.headers };
        for (const field of [
          "connection",
          "keep-alive",
          "transfer-encoding",
          "upgrade",
          "trailer",
        ])
          delete clean[field];
        res.writeHead(back.statusCode, clean);
        back.on("error", () => {
          count.upstreamErrors++;
          res.destroy();
        });
        back.pipe(res);
      },
    );
    out.on("socket", () => {
      if (!sockets.has(out.socket)) {
        sockets.add(out.socket);
        count.connections++;
      }
    });
    out.on("error", () => {
      if (!res.destroyed) count.upstreamErrors++;
      fail(502, "Local Docker service unavailable");
    });
    // Never replay a request with uncertain write status.
    out.setTimeout(1500000, () => out.destroy());
    res.on("close", () => {
      count.active--;
      if (!res.writableFinished) out.destroy();
      else count.responses++;
    });
    req.pipe(out);
  },
);
server.on("connection", () => count.accepted++);
server.listen(port, "127.0.0.1", () =>
  console.log(
    "AthenaPrep on http://localhost:" + port + " → loopback port " + upstream,
  ),
);
function report() {
  console.log(JSON.stringify({ ...count, epoch: Date.now() }));
}
process.on("SIGUSR2", report);
for (const signal of ["SIGTERM", "SIGINT"])
  process.once(signal, () => {
    server.close(() => {
      report();
      agent.destroy();
    });
  });
