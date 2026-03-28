"""Normalization utilities for app and website inputs.

These helpers convert simple user inputs into normalized fields used
for matching and storage.
"""
from __future__ import annotations

from typing import Dict, Any
from urllib.parse import urlparse
import re


ALIAS_MAP = {
    'vscode': {'normalized_name': 'vscode', 'process_hint': 'Code.exe', 'title_hint': 'Visual Studio Code'},
    'pycharm': {'normalized_name': 'pycharm', 'process_hint': 'pycharm64.exe', 'title_hint': 'PyCharm'},
    'word': {'normalized_name': 'word', 'process_hint': 'WINWORD.EXE', 'title_hint': 'Word'},
    'wps': {'normalized_name': 'wps', 'process_hint': 'wps.exe', 'title_hint': 'WPS'},
}


def normalize_app_input(user_input: str) -> Dict[str, Any]:
    """Normalize application input from the user.

    Returns a dict with keys:
    - original_input
    - normalized_name
    - process_hint (may be None)
    - title_hint (may be None)
    """
    if not user_input or not user_input.strip():
        raise ValueError('App name cannot be empty')

    original = user_input.strip()
    key = re.sub(r"\s+", '', original).lower()

    data = {'original_input': original, 'normalized_name': key,
            'process_hint': None, 'title_hint': None}

    # alias mapping
    if key in ALIAS_MAP:
        alias = ALIAS_MAP[key]
        data['normalized_name'] = alias['normalized_name']
        data['process_hint'] = alias.get('process_hint')
        data['title_hint'] = alias.get('title_hint')
    else:
        # default behavior: keep normalized name and use as title hint
        data['title_hint'] = original

    return data


def _strip_www(domain: str) -> str:
    return domain[4:] if domain.startswith('www.') else domain


def normalize_website_input(user_input: str) -> Dict[str, Any]:
    """Normalize a full URL into matching fields.

    Returns dict with keys:
    - original_input
    - normalized_domain
    - title_keyword
    """
    if not user_input or not user_input.strip():
        raise ValueError('URL cannot be empty')

    original = user_input.strip()
    parsed = urlparse(original)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f'Invalid URL: {original}')

    domain = parsed.netloc.lower()
    # remove port if present
    domain = domain.split(':')[0]
    domain = _strip_www(domain)

    # derive a simple title keyword hint
    # for domains like 'scholar.google.com', produce 'google scholar'
    parts = domain.split('.')
    title_hint = None
    if len(parts) >= 3 and parts[-2] in ('google', 'bing'):
        # special-case google subdomains
        title_hint = f"{parts[-2]} {parts[-3]}".strip()
    else:
        # use the main domain part
        title_hint = parts[0]

    # more user-friendly normalization
    title_keyword = title_hint.replace('-', ' ').replace('_', ' ')

    return {'original_input': original, 'normalized_domain': domain, 'title_keyword': title_keyword}
