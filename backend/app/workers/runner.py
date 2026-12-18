import logging
import threading

from app.core.database import SessionLocal
from app.services.model_registry import ensure_registered
from app.services.pipeline import claim_next, fail_interrupted, run_pipeline

logger = logging.getLogger("mindscribe.worker")


def worker_loop(stop: threading.Event) -> None:
    db = SessionLocal()
    try:
        ensure_registered(db)
    except Exception:
        logger.exception("Could not register trained models")
        db.rollback()
    try:
        interrupted = fail_interrupted(db)
        if interrupted:
            logger.warning("Marked %s job(s) interrupted by a restart as failed", interrupted)
    except Exception:
        logger.exception("Could not clear interrupted jobs")
        db.rollback()
    finally:
        db.close()

    while not stop.is_set():
        db = SessionLocal()
        recording_id = None
        try:
            recording_id = claim_next(db)
        except Exception:
            logger.exception("Could not claim a processing job")
            db.rollback()
        finally:
            db.close()
        if recording_id is None:
            stop.wait(2)
            continue
        db = SessionLocal()
        try:
            run_pipeline(db, recording_id)
        except Exception:
            logger.exception("Processing failed for %s", recording_id)
        finally:
            db.close()
