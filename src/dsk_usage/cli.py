from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .peak import offpeak_line, peak_line
from .track import format_money, update_today

BALANCE_URL = "https://api.deepseek.com/user/balance"
TIMEOUT_SECONDS = 10


def config_path() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "dsk-usage" / "api_key"


def state_path() -> Path:
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    return base / "dsk-usage" / "state.json"


def load_api_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    path = config_path()
    try:
        key = path.read_text().strip()
    except FileNotFoundError:
        key = ""
    except OSError as exc:
        raise RuntimeError(f"cannot read {path}: {exc}") from exc
    if not key:
        raise RuntimeError(f"missing API key: set DEEPSEEK_API_KEY or write it to {path}")
    return key


def fetch_balance(api_key: str) -> tuple[str, Decimal]:
    request = urllib.request.Request(
        BALANCE_URL,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise RuntimeError("DeepSeek rejected the API key") from exc
        raise RuntimeError(f"balance request failed: HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"balance request failed: {exc}") from exc

    infos = payload.get("balance_infos") or []
    if not infos:
        raise RuntimeError("balance response has no balance_infos")
    info = next((item for item in infos if item.get("currency") == "USD"), infos[0])
    try:
        return str(info["currency"]), Decimal(str(info["total_balance"]))
    except (KeyError, InvalidOperation) as exc:
        raise RuntimeError("unexpected balance response") from exc


def load_state(path: Path) -> dict | None:
    try:
        state = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return state if isinstance(state, dict) else None


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n")
    os.replace(tmp, path)


def main() -> int:
    try:
        api_key = load_api_key()
        now = datetime.now().astimezone()
        currency, balance = fetch_balance(api_key)
        path = state_path()
        spent, state = update_today(load_state(path), currency, balance, now)
        save_state(path, state)
    except (RuntimeError, OSError, KeyError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"today ~{format_money(spent, currency)}")
    print(peak_line(now))
    print(offpeak_line(now))
    print(f"balance {format_money(balance, currency)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
