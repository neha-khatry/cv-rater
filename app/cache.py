import hashlib
import os
from pathlib import Path
from pydantic import BaseModel

CACHE_DIR = Path(".cache")
CACHE_DIR.mkdir(exist_ok=True)

def _disabled() -> bool:
    return os.getenv("CACHE_DISABLED") == "1"

def _path(namespace: str, key: str) -> Path:
    digest = hashlib.sha256(key.encode()).hexdigest()[:24]
    return CACHE_DIR / f"{namespace}-{digest}.json"

def cache_get(namespace: str, key: str, model: type[BaseModel]):
    if _disabled():
        return None
    p = _path(namespace, key)
    return model.model_validate_json(p.read_text()) if p.exists() else None

def cache_set(namespace: str, key: str, value: BaseModel) -> None:
    if _disabled():
        return
    _path(namespace, key).write_text(value.model_dump_json())
