"""User workspace configuration loader/saver."""
from __future__ import annotations

import json
import os
from typing import Dict, List


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PATH = os.path.join(ROOT, 'user_workspace.json')


def load_user_workspace(path: str = DEFAULT_PATH) -> Dict[str, List[str]]:
    """Load user workspace config with backward-compatible defaults."""
    if not os.path.exists(path):
        return {'processes': [], 'title_keywords': [], 'workspace_entries': []}

    try:
        with open(path, 'r', encoding='utf-8') as file:
            raw = json.load(file) or {}
    except Exception:
        return {'processes': [], 'title_keywords': [], 'workspace_entries': []}

    processes = [str(item) for item in (raw.get('processes') or [])]
    title_keywords = [str(item) for item in (raw.get('title_keywords') or [])]
    workspace_entries = [str(item) for item in (raw.get('workspace_entries') or [])]

    return {
        'processes': processes,
        'title_keywords': title_keywords,
        'workspace_entries': workspace_entries,
    }


def save_user_workspace(data: Dict[str, List[str]], path: str = DEFAULT_PATH) -> bool:
    """Save user workspace config."""
    payload = {
        'processes': list(data.get('processes', [])),
        'title_keywords': list(data.get('title_keywords', [])),
        'workspace_entries': list(data.get('workspace_entries', [])),
    }

    try:
        with open(path, 'w', encoding='utf-8') as file:
            json.dump(payload, file, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


def load_workspace_entries(path: str = DEFAULT_PATH) -> List[str]:
    return load_user_workspace(path).get('workspace_entries', [])


def save_workspace_entries(entries: List[str], path: str = DEFAULT_PATH) -> bool:
    config = load_user_workspace(path)
    config['workspace_entries'] = list(entries)
    return save_user_workspace(config, path)
