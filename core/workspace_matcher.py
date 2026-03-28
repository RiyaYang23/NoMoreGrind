"""Workspace matcher that loads matching rules from SQLite via repository.

This matcher implements the runtime matching strategy described in the PRD:
- App matching: prefer process_hint, fallback to title_hint/normalized_name
- Website matching: only when current process is a browser, match title_keyword
"""
from __future__ import annotations

from typing import Optional, Dict, Any, List
from core import workspace_repository
import re


_BROWSERS = {'chrome.exe', 'msedge.exe', 'firefox.exe'}


class WorkspaceMatcher:
    """Load enabled matching rules from repository and perform window matching.

    The matcher keeps rules in memory for fast runtime checks. Call
    `reload_rules()` to refresh from the database.
    """

    def __init__(self) -> None:
        self.reload_rules()

    def reload_rules(self) -> None:
        rules = workspace_repository.get_enabled_matching_rules()
        # apps: list of dicts with fields including workspace_id, process_hint, title_hint, normalized_name
        self.app_rules: List[Dict[str, Any]] = rules.get('apps', [])
        # websites: dicts with normalized_domain and title_keyword
        self.website_rules: List[Dict[str, Any]] = rules.get('websites', [])

    def _match_app_by_process(self, process_name: Optional[str]) -> List[int]:
        if not process_name:
            return []
        pname = process_name.lower()
        matches: List[int] = []
        for r in self.app_rules:
            ph = r.get('process_hint')
            if ph and ph.lower() == pname:
                matches.append(r['workspace_id'])
        return matches

    def _match_app_by_title_or_name(self, title: Optional[str]) -> List[int]:
        matches: List[int] = []
        t = (title or '').lower()
        for r in self.app_rules:
            # title_hint match
            th = (r.get('title_hint') or '').lower()
            if th and th in t:
                matches.append(r['workspace_id'])
                continue
            # normalized_name match against title
            nn = (r.get('normalized_name') or '').lower()
            if nn and nn in t:
                matches.append(r['workspace_id'])
        return matches

    def _match_website_by_title(self, title: Optional[str]) -> List[int]:
        matches: List[int] = []
        t = (title or '').lower()
        for r in self.website_rules:
            kw = (r.get('title_keyword') or '').lower()
            if kw and kw in t:
                matches.append(r['workspace_id'])
        return matches

    def match_window(self, process_name: Optional[str], window_title: Optional[str]) -> Optional[int]:
        """Return a matched workspace_id or None.

        Matching order:
        1. App process_hint exact match
        2. App title / normalized_name contains
        3. If process is a browser, website title_keyword contains
        First matching workspace_id is returned (prioritize earlier rules).
        """
        # 1. process match
        app_proc_matches = self._match_app_by_process(process_name)
        if app_proc_matches:
            return app_proc_matches[0]

        # 2. title/name match
        app_title_matches = self._match_app_by_title_or_name(window_title)
        if app_title_matches:
            return app_title_matches[0]

        # 3. website match only when browser
        if process_name and process_name.lower() in _BROWSERS:
            web_matches = self._match_website_by_title(window_title)
            if web_matches:
                return web_matches[0]

        return None


if __name__ == '__main__':
    # quick demo when run directly
    workspace_repository.ensure_db_initialized()
    workspace_repository.seed_defaults_if_empty()
    m = WorkspaceMatcher()
    print('Loaded', len(m.app_rules), 'app rules and',
          len(m.website_rules), 'website rules')
