"""CPU-only constrained decoding. Only the server reads the model weights."""

from functools import lru_cache
from pathlib import Path
import os
from hashlib import sha256
from threading import Lock
import time

REPO = "HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
FILES = {
    "tokenizer.json": "9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c",
    "model_quantized.onnx": "ecc1a19eece6494e2963cf74f78ace35916e8d0b803168ddd41db00979f18e39",
}
LOCK = Lock()


def folder():
    return (
        Path(
            os.getenv("MODEL_DIR", Path(os.getenv("ATHENA_HOME", ".state")) / "models")
        )
        / "compact"
    )


def check(path):
    from hashlib import file_digest

    with path.open("rb") as fp:
        if file_digest(fp, "sha256").hexdigest() != FILES[path.name]:
            raise ValueError("Model checksum mismatch")


def install():
    from urllib.request import urlopen
    from shutil import copyfileobj
    from tempfile import TemporaryDirectory

    folder().mkdir(exist_ok=True, parents=True)
    for name in FILES:
        dest = folder() / name
        if dest.is_file():
            check(dest)
            continue
        prefix = "onnx/" if name.endswith(".onnx") else ""
        with TemporaryDirectory(dir=folder()) as tmp:
            out = Path(tmp) / name
            with (
                urlopen(
                    f"https://huggingface.co/{REPO}/resolve/{REVISION}/{prefix}{name}",
                    timeout=180,
                ) as src,
                out.open("wb") as f,
            ):
                copyfileobj(src, f)
            check(out)
            out.replace(dest)


@lru_cache(maxsize=1)
def load():
    from tokenizers import Tokenizer
    from onnxruntime import SessionOptions, InferenceSession

    for name in FILES:
        check(folder() / name)
    opts = SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
    model = InferenceSession(
        str(folder() / "model_quantized.onnx"),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )
    tokenizer = Tokenizer.from_file(str(folder() / "tokenizer.json"))
    return tokenizer, model


def choose(candidates, goal):
    """Constrain the completion to a single candidate label, without sharing keys."""
    import numpy as np

    if len(candidates) != 4:
        raise ValueError("Four proposals required")
    labels = "ABCD"
    choices = "\n".join(f"{k}. {s}" for k, s in zip(labels, candidates))
    text = f"<|im_start|>user\nChoose a realistic quantitative reasoning problem for {goal}. Preserve the constraints and prefer clean arithmetic. Select A, B, C or D.\n{choices}<|im_end|>\n<|im_start|>assistant\n"
    with LOCK:
        t, m = load()
        start = time.perf_counter()
        ids = t.encode(text, add_special_tokens=False).ids
        if len(ids) > 1024:
            raise ValueError("Candidate context too long")
        x = np.array([ids], dtype=np.int64)
        kv = np.zeros((1, 3, 0, 64), dtype=np.float32)
        inputs = {
            f"past_key_values.{i}.{side}": kv
            for i in range(30)
            for side in ("key", "value")
        }
        inputs.update(
            input_ids=x,
            attention_mask=np.ones_like(x),
            position_ids=np.arange(len(ids), dtype=np.int64)[None, :],
        )
        logits = m.run(["logits"], inputs)[0][0, -1]
        scores = logits[[t.token_to_id(k) for k in labels]].astype(np.float64)
        if not np.all(np.isfinite(scores)):
            raise ValueError("Invalid candidate scores")
        selection = int(scores.argmax())
        return selection, dict(
            model=REPO,
            revision=REVISION,
            prompt_sha256=sha256(text.encode()).hexdigest(),
            input_tokens=len(ids),
            scores=[round(float(x), 4) for x in scores],
            selected=labels[selection],
            ms=round(1000 * (time.perf_counter() - start), 1),
        )


if __name__ == "__main__":
    install()
