"""curl-based downloader: устойчивее к VPN-туннелям и медленным TCP.

httpx через Mullvad VPN рвёт стримы (ConnectTimeout / read-timeout) на
тех же URL'ах, на которых subprocess curl стабильно качает на 2.5 МБ/с.
Используем curl как backend для всех тяжёлых скачек.

curl возможности, которые мы используем:
- -C - : resume с того места где оборвалось (Range header).
- --retry N --retry-delay S : retry на сетевых ошибках с back-off.
- --max-time : общий timeout (от старта до конца). Большое число для
  больших файлов.
- --connect-timeout : только установка соединения.
- -A : User-Agent (некоторые серверы требуют что-то отличное от curl/X.Y).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


DEFAULT_UA = "Mozilla/5.0 (Macintosh; ethno-carty research)"


def curl_download(
    url: str,
    dst: Path,
    min_size: int = 100_000,
    max_time: int = 1800,        # общий timeout, до 30 минут на файл
    connect_timeout: int = 30,
    retries: int = 5,
    retry_delay: int = 5,
    ua: str = DEFAULT_UA,
) -> bool:
    """Качает url в dst через curl с retry+resume. Возвращает True при успехе.

    Если dst уже существует и больше min_size — silent cache hit.
    """
    if dst.exists() and dst.stat().st_size >= min_size:
        return True
    if shutil.which("curl") is None:
        raise RuntimeError("curl не установлен; нужен для устойчивых скачек")
    dst.parent.mkdir(parents=True, exist_ok=True)
    # curl -C - : resume; если файла нет — стартует с 0
    cmd = [
        "curl", "-fL", "--silent", "--show-error",
        "-A", ua,
        "-C", "-",
        "--retry", str(retries),
        "--retry-delay", str(retry_delay),
        "--retry-connrefused",
        "--connect-timeout", str(connect_timeout),
        "--max-time", str(max_time),
        "-o", str(dst),
        url,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode == 0:
            return True
        print(f"  ⚠ curl exit {result.returncode}: {result.stderr.strip()[:200]}")
        return False
    except Exception as e:
        print(f"  ⚠ curl exception: {e}")
        return False
