"""Explicit one-time download; demo inference itself is offline."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
MODEL = "intfloat/multilingual-e5-small"
REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"


def main():
    from sentence_transformers import SentenceTransformer
    destination = ROOT / "models/semantic_encoder"
    model = SentenceTransformer(MODEL, revision=REVISION, cache_folder=str(ROOT / ".cache/huggingface"), device="cpu")
    model.max_seq_length = 256
    model.save(str(destination))
    (ROOT / "models/encoder_manifest.json").write_text(json.dumps({"model": MODEL, "revision": REVISION, "dimensions": 384, "max_message_tokens": 256, "prefix": "query: ", "fine_tuned": False}, indent=2))
    print(f"Saved pinned encoder locally: {destination}")


if __name__ == "__main__":
    main()
