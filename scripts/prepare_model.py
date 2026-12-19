"""Import the exact GGUF used by the local trials into an existing Ollama server."""

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

import httpx

DIGESTS = {
    "4B": "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4",
    "9B": "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8",
}


def prepare(name):
    url = f"https://huggingface.co/unsloth/Qwen3.5-{name}-GGUF/resolve/main/Qwen3.5-{name}-Q4_K_M.gguf"
    h = hashlib.sha256()
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "model.gguf"
        print("Downloading", url, flush=True)
        with (
            httpx.stream("GET", url, follow_redirects=True, timeout=120) as res,
            dest.open("wb") as f,
        ):
            res.raise_for_status()
            for block in res.iter_bytes():
                h.update(block)
                f.write(block)
        if h.hexdigest() != DIGESTS[name]:
            raise ValueError("Unexpected weights. Check model revision.")
        (Path(d) / "Modelfile").write_text(
            "FROM ./model.gguf\nPARAMETER num_ctx 4096\n"
        )
        subprocess.run(
            ["ollama", "create", "athena:" + name.lower(), "-f", "Modelfile"],
            cwd=d,
            check=True,
        )


if __name__ == "__main__":
    prepare(sys.argv[1].upper())
