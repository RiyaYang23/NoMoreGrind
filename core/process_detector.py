"""Process detection helpers using psutil.

Provides functions to detect running processes that match given
keyword(s). Matching inspects process name, executable path and
command line for keyword occurrences (case-insensitive).
"""
from __future__ import annotations

import re
from typing import Iterable, List, Dict

import psutil


def _normalize_keyword(k: str) -> str:
    return re.sub(r"\s+", "", (k or "").lower())


def detect_running_apps_for_keywords(keywords: Iterable[str]) -> List[Dict[str, str]]:
    """Return a list of running processes that match any of the keywords.

    Each returned item is a dict with keys: pid, name, match_keyword.
    Matching is case-insensitive and checks process.name(), proc.exe()
    and proc.cmdline().
    """
    kw = [_normalize_keyword(k) for k in keywords if k]
    if not kw:
        return []

    matches = []
    for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        try:
            info = proc.info
            name = (info.get('name') or '')
            exe = (info.get('exe') or '')
            cmd = ' '.join(info.get('cmdline') or [])
            hay = ' '.join([name, exe, cmd]).lower()
            for k in kw:
                if k and k in re.sub(r"\s+", "", hay):
                    matches.append({
                        'pid': str(info.get('pid')),
                        'name': name or exe or cmd,
                        'match_keyword': k,
                    })
                    break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        except Exception:
            continue

    return matches


def detect_running_apps_for_workspace_name(workspace_name: str) -> List[Dict[str, str]]:
    """Convenience wrapper: use workspace name as single keyword."""
    return detect_running_apps_for_keywords([workspace_name])
