"""Keyword and alias helpers for runtime workspace matching."""
from __future__ import annotations

from typing import Optional, List, Dict, Any


_APP_ALIAS_MAP = {
    'vscode': ['vscode', 'code', 'code.exe', 'visual studio code'],
    'pycharm': ['pycharm', 'pycharm64', 'pycharm64.exe'],
    'word': ['word', 'winword', 'winword.exe'],
    'wps': ['wps', 'wps.exe'],
    'chrome': ['chrome', 'chrome.exe', 'google chrome'],
    'chatgpt': ['chatgpt'],
}

_WEB_ALIAS_MAP = {
    'overleaf': ['overleaf'],
    'google scholar': ['google scholar', 'scholar'],
    'scholar': ['scholar', 'google scholar'],
    'chatgpt': ['chatgpt'],
}


def normalize_keyword(text: str) -> str:
    """Trim, lowercase and collapse repeated spaces."""
    return ' '.join((text or '').strip().lower().split())


def _compact_text(text: Optional[str]) -> str:
    return normalize_keyword(text or '').replace(' ', '')


def _dedupe_aliases(aliases: List[str]) -> List[str]:
    result: List[str] = []
    seen = set()
    for alias in aliases:
        normalized = normalize_keyword(alias)
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def expand_app_aliases(user_input: str) -> List[str]:
    normalized = normalize_keyword(user_input)
    if not normalized:
        return []

    aliases = [normalized]
    aliases.extend(_APP_ALIAS_MAP.get(normalized, []))

    if '.' not in normalized and ' ' not in normalized:
        aliases.append(f'{normalized}.exe')

    return _dedupe_aliases(aliases)


def expand_website_aliases(keyword: str) -> List[str]:
    normalized = normalize_keyword(keyword)
    if not normalized:
        return []

    aliases = [normalized]
    aliases.extend(_WEB_ALIAS_MAP.get(normalized, []))
    return _dedupe_aliases(aliases)


def alias_matches_text(alias: str, text: Optional[str]) -> bool:
    if not alias:
        return False

    normalized_text = normalize_keyword(text or '')
    compact_alias = alias.replace(' ', '')
    compact_text = _compact_text(text)
    return alias in normalized_text or compact_alias in compact_text


def analyze_rule_match(
    aliases: List[str],
    process_name: Optional[str],
    window_title: Optional[str],
    check_process: bool,
    check_title: bool,
) -> Dict[str, Any]:
    process_hits: List[Dict[str, bool]] = []
    title_hits: List[Dict[str, bool]] = []

    matched_alias = ''
    matched_field = ''

    if check_process:
        for alias in aliases:
            matched = alias_matches_text(alias, process_name)
            process_hits.append({'alias': alias, 'matched': matched})
            if matched and not matched_alias:
                matched_alias = alias
                matched_field = 'process_name'

    if check_title:
        for alias in aliases:
            matched = alias_matches_text(alias, window_title)
            title_hits.append({'alias': alias, 'matched': matched})
            if matched and not matched_alias:
                matched_alias = alias
                matched_field = 'window_title'

    process_match = any(item['matched'] for item in process_hits)
    title_match = any(item['matched'] for item in title_hits)
    final_match = process_match or title_match

    return {
        'aliases': aliases,
        'process_hits': process_hits,
        'title_hits': title_hits,
        'process_match': process_match,
        'title_match': title_match,
        'final_match': final_match,
        'matched_alias': matched_alias,
        'matched_field': matched_field,
    }
