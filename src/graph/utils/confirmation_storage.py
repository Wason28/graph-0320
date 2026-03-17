import os
import json
import time
from typing import Any, Dict, Optional

from .uid_utils import uid

DATA_DIR = os.path.join(os.getcwd(), "data", "confirmations")


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def get_file_path(thread_id: str) -> str:
    return os.path.join(DATA_DIR, f"{thread_id}.json")


def load_confirmations(thread_id: str) -> Dict[str, Any]:
    ensure_data_dir()
    file_path = get_file_path(thread_id)
    if not os.path.exists(file_path):
        return {}
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_confirmations(thread_id: str, data: Dict[str, Any]) -> None:
    ensure_data_dir()
    file_path = get_file_path(thread_id)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def issue_confirmation(thread_id: str, operation: str, payload: Dict[str, Any], ttl_ms: int = 10 * 60 * 1000) -> str:
    token = uid(9)
    now = int(time.time() * 1000)
    data = load_confirmations(thread_id)
    data[operation] = {
        "token": token,
        "payload": payload,
        "issuedAt": now,
        "expiresAt": now + ttl_ms,
    }
    save_confirmations(thread_id, data)
    return token


def verify_confirmation(thread_id: str, operation: str, token: str) -> Optional[Dict[str, Any]]:
    data = load_confirmations(thread_id)
    item = data.get(operation)
    if not isinstance(item, dict):
        return None
    if item.get("token") != token:
        return None
    expires_at = item.get("expiresAt")
    now = int(time.time() * 1000)
    if isinstance(expires_at, int) and now > expires_at:
        return None
    payload = item.get("payload")
    return payload if isinstance(payload, dict) else {}


def clear_confirmation(thread_id: str, operation: str) -> None:
    data = load_confirmations(thread_id)
    if operation in data:
        data.pop(operation, None)
        save_confirmations(thread_id, data)
