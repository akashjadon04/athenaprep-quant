import { build } from "vite";
import {
  copyFile,
  writeFile,
  readFile,
  readdir,
  unlink,
} from "node:fs/promises";
await build({
  root: "preview",
  configFile: "vite.config.ts",
  base: "./",
  build: { outDir: "../../docs", assetsDir: "interactive", emptyOutDir: false },
});
await copyFile("../data/inspection/instructor.json", "../docs/examples.json");
await copyFile(
  "../data/qualification/report.json",
  "../docs/qualification.json",
);
await copyFile("../data/hard/report.json", "../docs/hard.json");
await copyFile("../data/challenge_run/report.json", "../docs/challenges.json");
await copyFile("../data/confirm/report.json", "../docs/confirm.json");
await writeFile("../docs/.nojekyll", "");
const entry = await readFile("../docs/index.html", "utf8");
for (const file of await readdir("../docs/interactive")) {
  if (
    /^(index|hosted)-[a-zA-Z0-9_-]+\.(css|js)$/.test(file) &&
    !entry.includes(file) &&
    !(
      await readFile(
        "../docs/" + entry.match(/src="\.\/(interactive\/index-[^"]+\.js)"/)[1],
        "utf8",
      )
    ).includes(file)
  )
    await unlink("../docs/interactive/" + file);
}
