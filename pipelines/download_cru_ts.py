"""CRU TS 4.07 — помесячные T и P за 1901–2022 для расчёта вариативности.

Источник: Climatic Research Unit (UEA), Harris et al. 2020.
   https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.07/
Лицензия: CC-BY (некоммерческое + research).

Скачиваем два большых .nc.gz (tmp и pre) на 1901–2022, 0.5° глобально.
Вариативность (стандартное отклонение помесячно за весь период) считается
в build_climate_variability.py.

Использование:
    uv run python -m pipelines.download_cru_ts
"""
from __future__ import annotations

from pathlib import Path

import httpx
import typer

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "cru_ts"

BASE = "https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.07/cruts.2304141047.v4.07"
FILES = {
    "tmp": f"{BASE}/tmp/cru_ts4.07.1901.2022.tmp.dat.nc.gz",  # ~171 МБ
    "pre": f"{BASE}/pre/cru_ts4.07.1901.2022.pre.dat.nc.gz",  # ~236 МБ
}

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 100_000_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e6:.0f} МБ)")
        return
    typer.echo(f"  • {dst.name}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    # CRU UEA сервер медленный (~130 КБ/с) и может прерывать соединение —
    # делаем 5 попыток с возобновлением через Range header.
    headers = {"User-Agent": "Mozilla/5.0 (ethno-carty research)"}
    for attempt in range(5):
        try:
            existing = dst.stat().st_size if dst.exists() else 0
            range_headers = dict(headers)
            if existing > 0:
                range_headers["Range"] = f"bytes={existing}-"
                typer.echo(f"    resume from {existing / 1e6:.0f} МБ")
            mode = "ab" if existing > 0 else "wb"
            with httpx.stream("GET", url, headers=range_headers,
                              follow_redirects=True, timeout=httpx.Timeout(60.0, read=180.0)) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0)) + existing
                done = existing
                with dst.open(mode) as f:
                    for chunk in r.iter_bytes(chunk_size=4 << 20):
                        f.write(chunk)
                        done += len(chunk)
                        if total:
                            pct = 100 * done / total
                            typer.echo(f"\r    {pct:5.1f}% ({done / 1e6:.0f} МБ)", nl=False)
            typer.echo("")
            return
        except (httpx.HTTPError, OSError) as e:
            typer.echo(f"\n  ⚠ попытка {attempt + 1}/5 прервалась: {e}; ретрай")
    raise RuntimeError(f"не удалось скачать {url} за 5 попыток")


@app.command()
def main() -> None:
    for var, url in FILES.items():
        dst = RAW_DIR / f"cru_ts4.07.1901.2022.{var}.dat.nc.gz"
        _download(url, dst)
    typer.echo(f"  ✓ raw в {RAW_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    app()
