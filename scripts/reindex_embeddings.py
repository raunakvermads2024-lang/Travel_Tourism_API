"""Generate or refresh stored destination embeddings in bounded batches."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

import models  # noqa: E402
from database import SessionLocal, engine  # noqa: E402
from migrations import ensure_sqlite_schema  # noqa: E402
from search_engine import embed_texts, text_for_destination  # noqa: E402


def main() -> None:
    models.Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema(engine)
    db = SessionLocal()
    try:
        places = db.query(models.Destination).order_by(models.Destination.id).all()
        for offset in range(0, len(places), 64):
            batch = places[offset:offset + 64]
            vectors, model_name = embed_texts([text_for_destination(place) for place in batch])
            for place, vector in zip(batch, vectors):
                place.embedding = json.dumps(vector)
                place.embedding_model = model_name
            db.commit()
            print(f"Indexed {min(offset + len(batch), len(places))}/{len(places)} destinations")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
