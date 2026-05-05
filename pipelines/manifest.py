"""Простой манифест файлов для идемпотентности пайплайнов.

Сохраняет в JSON {относительный_путь: {size, mtime, sha256?}}. Перед загрузкой
большого файла пайплайн проверяет: если файл есть и size совпадает — пропускаем.
sha256 опционально (когда источник публикует контрольные суммы).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TypedDict


class Entry(TypedDict, total=False):
    size: int
    mtime: float
    sha256: str


def load(path: Path) -> dict[str, Entry]:
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def save(path: Path, data: dict[str, Entry]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def is_fresh(file_path: Path, expected_size: int | None = None) -> bool:
    """Файл считается свежим, если существует и (опц.) размер совпадает."""
    if not file_path.exists():
        return False
    if expected_size is not None and file_path.stat().st_size != expected_size:
        return False
    return True
