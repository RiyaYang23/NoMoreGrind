"""Settings service using QSettings for simple app preferences.

This module wraps QSettings but falls back to a simple JSON file when
PySide6 is not available (helpful for headless testing).
"""
from __future__ import annotations

import json
import os
from typing import Any

try:
    from PySide6.QtCore import QSettings
    _HAS_QT = True
except Exception:
    _HAS_QT = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALLBACK_PATH = os.path.join(ROOT, 'data', 'settings.json')


def _ensure_fallback_dir():
    os.makedirs(os.path.dirname(FALLBACK_PATH), exist_ok=True)


class SettingsService:
    def __init__(self, organization: str = 'NoMoreGrind', application: str = 'NoMoreGrind'):
        self._use_qt = _HAS_QT
        if self._use_qt:
            self._settings = QSettings(organization, application)
        else:
            _ensure_fallback_dir()
            if not os.path.exists(FALLBACK_PATH):
                with open(FALLBACK_PATH, 'w', encoding='utf-8') as f:
                    json.dump({}, f)

    def set(self, key: str, value: Any) -> None:
        if self._use_qt:
            self._settings.setValue(key, value)
        else:
            with open(FALLBACK_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            data[key] = value
            with open(FALLBACK_PATH, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default: Any = None) -> Any:
        if self._use_qt:
            v = self._settings.value(key, default)
            return v
        else:
            with open(FALLBACK_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data.get(key, default)
