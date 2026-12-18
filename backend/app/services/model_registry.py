import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ml.inference import metrics_document
from app.models.knowledge import ModelVersion


def ensure_registered(db: Session) -> list[ModelVersion]:
    existing = db.scalars(select(ModelVersion).order_by(ModelVersion.name)).all()
    if existing:
        return list(existing)
    try:
        document = metrics_document()
    except Exception:
        return []
    for name, metrics in document["models"].items():
        db.add(
            ModelVersion(
                name=name,
                version=str(document.get("version", "1")),
                artifact=f"{name}.pkl",
                metrics_json=json.dumps(metrics),
            )
        )
    db.commit()
    return list(db.scalars(select(ModelVersion).order_by(ModelVersion.name)).all())


def registered_count(db: Session) -> int:
    return int(db.scalar(select(func.count()).select_from(ModelVersion)) or 0)
