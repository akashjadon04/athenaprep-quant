import hashlib
import os
import re
import time
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np
import onnxruntime as ort
from rank_bm25 import BM25Okapi
from tokenizers import Tokenizer

from .domain import RULES, SOURCES

HOME = Path(os.environ.get("ATHENA_HOME", ".state"))
MODELS = Path(os.environ.get("MODEL_DIR", HOME / "models"))
WEIGHTS = [
    (
        "BAAI/bge-small-en-v1.5",
        "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
        "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35",
    ),
    (
        "cross-encoder/ms-marco-MiniLM-L6-v2",
        "233902d25c440f23af6f7d6e94d2946bac0bee0a",
        "5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a",
    ),
]


def fetch():
    import httpx

    MODELS.mkdir(exist_ok=True, parents=True)
    for i, (repo, rev, digest) in enumerate(WEIGHTS):
        for name, sha in [
            ("onnx/model.onnx", digest),
            (
                "tokenizer.json",
                "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
            ),
        ]:
            dest = MODELS / f"{i}-{Path(name).name}"
            if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == sha:
                continue
            tmp = dest.with_suffix(".part")
            with (
                httpx.stream(
                    "GET",
                    f"https://huggingface.co/{repo}/resolve/{rev}/{name}",
                    follow_redirects=True,
                    timeout=120,
                ) as res,
                tmp.open("wb") as f,
            ):
                res.raise_for_status()
                for block in res.iter_bytes():
                    f.write(block)
            if hashlib.sha256(tmp.read_bytes()).hexdigest() != sha:
                raise ValueError("Model checksum failed")
            tmp.replace(dest)


class Encoder:
    def __init__(self, i):
        tok = Tokenizer.from_file(str(MODELS / f"{i}-tokenizer.json"))
        tok.enable_padding()
        tok.enable_truncation(max_length=384)
        self.tokenizer = tok
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(MODELS / f"{i}-model.onnx"),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )

    def __call__(self, texts):
        encoded = self.tokenizer.encode_batch(texts)
        arrays = {
            "input_ids": "ids",
            "attention_mask": "attention_mask",
            "token_type_ids": "type_ids",
        }
        inputs = {
            x.name: np.array([getattr(t, arrays[x.name]) for t in encoded], np.int64)
            for x in self.session.get_inputs()
        }
        output = self.session.run(None, inputs)[0]
        if output.ndim == 2:
            return output.ravel()
        vectors = np.ascontiguousarray(output[:, 0, :])
        faiss.normalize_L2(vectors)
        return vectors


def words(s):
    return re.findall(r"[a-z]+", s.lower())


def card(i):
    r = RULES[i]
    return {
        "id": f"QA-{i + 1:02}",
        "name": r.name,
        "method": r.method,
        "trap": r.trap,
        "source": "https://openstax.org/books/elementary-algebra-2e/pages/"
        + SOURCES[i // 6],
    }


@lru_cache(maxsize=1)
def index():
    return Index()


class Index:
    def __init__(self):
        os.environ["ANONYMIZED_TELEMETRY"] = "False"
        import chromadb
        from llama_index.core import Document
        from llama_index.core.ingestion import IngestionPipeline
        from llama_index.core.node_parser import SentenceSplitter

        docs = [
            Document(
                text=f"{r.name}. {r.method} {r.trap}",
                metadata=card(i),
                id_=card(i)["id"],
            )
            for i, r in enumerate(RULES)
        ]
        nodes = IngestionPipeline(
            transformations=[SentenceSplitter(chunk_size=1024, chunk_overlap=0)],
            disable_cache=True,
        ).run(documents=docs)
        self.docs = [n.text for n in nodes]
        self.ids = [n.metadata["id"] for n in nodes]
        if len(self.docs) != len(RULES):
            raise ValueError("One node per method expected")
        self.digest = hashlib.sha256(
            (str(WEIGHTS) + str([n.metadata for n in nodes])).encode()
        ).hexdigest()
        self.encoder = Encoder(0)
        self.rerank = Encoder(1)
        self.bm25 = BM25Okapi([words(t) for t in self.docs])
        self.vec = self.encoder(self.docs)
        self.flat = faiss.IndexFlatIP(self.vec.shape[1])
        self.flat.add(self.vec)
        self.client = (
            chromadb.EphemeralClient()
            if os.getenv("STATELESS_INDEX")
            else chromadb.PersistentClient(path=str(HOME / "chroma"))
        )
        self.db = self.client.get_or_create_collection(
            "methods-" + self.digest[:14],
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )
        if self.db.count() != len(self.docs):
            self.db.upsert(
                ids=self.ids,
                documents=self.docs,
                metadatas=[n.metadata for n in nodes],
                embeddings=self.vec.tolist(),
            )

    @lru_cache(maxsize=2048)
    def vector(self, t):
        return self.encoder([t])[0]

    def search(self, query, mode="Hybrid"):
        started = time.perf_counter()
        lexical = np.argsort(-self.bm25.get_scores(words(query))).tolist()
        vector = self.vector(query).reshape(1, -1)
        dense = self.flat.search(vector, len(self.docs))[1][0].tolist()
        ids = self.db.query(
            query_embeddings=vector.tolist(),
            n_results=len(self.docs),
            include=["distances"],
        )["ids"][0]
        ranked = [self.ids.index(x) for x in ids]
        fusion = sorted(
            lexical,
            key=lambda i: -(1 / (20 + lexical.index(i)) + 1 / (20 + ranked.index(i))),
        )
        methods = {"BM25": lexical, "Dense": dense, "Hybrid": fusion}
        if mode in ("Rerank", "all"):
            scores = self.rerank([(query, self.docs[i]) for i in fusion[:8]])
            methods["Rerank"] = [fusion[i] for i in np.argsort(-scores)]
        if mode == "all":
            return methods
        return {
            "cards": [card(i) for i in methods[mode][:3]],
            "snapshot": self.digest,
            "ms": round(1000 * (time.perf_counter() - started), 2),
        }

    def nearest(self, stem, bank):
        if not bank:
            return None
        matrix = np.stack([self.vector(t) for t in bank])
        flat = faiss.IndexFlatIP(matrix.shape[1])
        flat.add(matrix)
        score, indices = flat.search(self.vector(stem).reshape(1, -1), 1)
        return {"stem": bank[indices[0, 0]], "score": round(float(score[0, 0]), 5)}


if __name__ == "__main__":
    fetch()
    print(index().search("equal distances on a return journey", "Rerank"))
