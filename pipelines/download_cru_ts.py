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
# Декадные файлы (по ~14 МБ tmp / ~20 МБ pre × 12 декад) гораздо
# стабильнее на UEA-сервере, чем единый 1901-2022 файл (~171/236 МБ),
# который не дотягивается из-за разрывов соединения.
DECADES = [
    (1901, 1910), (1911, 1920), (1921, 1930), (1931, 1940),
    (1941, 1950), (1951, 1960), (1961, 1970), (1971, 1980),
    (1981, 1990), (1991, 2000), (2001, 2010), (2011, 2020),
    (2021, 2022),
]
VAR_DIRS = {"tmp": "tmp", "pre": "pre"}

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    # Декадные файлы 10-25 МБ; считаем кэшем если ≥ 5 МБ.
    if dst.exists() and dst.stat().st_size > 5_000_000:
        return  # silent cache hit для краткости логов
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
    failed = []
    for var, dir_name in VAR_DIRS.items():
        for y0, y1 in DECADES:
            url = f"{BASE}/{dir_name}/cru_ts4.07.{y0}.{y1}.{var}.dat.nc.gz"
            dst = RAW_DIR / f"cru_ts4.07.{y0}.{y1}.{var}.dat.nc.gz"
            try:
                _download(url, dst)
            except Exception as e:
                typer.echo(f"  ⚠ {dst.name}: {e}")
                failed.append(dst.name)
    n_total = len(VAR_DIRS) * len(DECADES)
    n_ok = n_total - len(failed)
    typer.echo(f"  ✓ {n_ok}/{n_total} декад в {RAW_DIR.relative_to(ROOT)}")
    if failed:
        typer.echo(f"  ⚠ упало: {failed}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
