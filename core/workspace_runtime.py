"""SQLite-only runtime workspace matching with separate app/web pipelines."""
from __future__ import annotations

import os
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

from core import activity_detector, workspace_repository
from core.keyword_matcher import (
    analyze_rule_match,
    alias_matches_text,
    expand_app_aliases,
    expand_website_aliases,
    normalize_keyword,
)
from core.user_config import load_workspace_entries, save_workspace_entries


_BROWSER_PROCESSES = {
    'chrome.exe',
    'msedge.exe',
    'firefox.exe',
    'brave.exe',
    'opera.exe',
}
_BROWSER_PROCESS_ALIASES = [
    'chrome',
    'chrome.exe',
    'msedge',
    'msedge.exe',
    'microsoft edge',
    'firefox',
    'firefox.exe',
    'brave',
    'brave.exe',
    'opera',
    'opera.exe',
]
_memory_workspace_entries: List[Dict[str, str]] = []
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA_DIR = os.path.join(_ROOT, 'data')
_RUNTIME_LOG_PATH = os.path.join(_DATA_DIR, 'runtime_match.log')


def list_workspace_entries() -> List[Dict[str, str]]:
    """Expose persisted user entries for the UI layer."""
    entries = []
    for item in load_workspace_entries():
        normalized_keyword = normalize_keyword(item)
        if normalized_keyword:
            entries.append({
                'workspace_name': item,
                'user_input': item,
                'normalized_keyword': normalized_keyword,
                'source': 'user-config',
            })
    return entries


def add_workspace_entry(user_input: str) -> Dict[str, str]:
    clean_input = (user_input or '').strip()
    normalized_keyword = normalize_keyword(clean_input)
    if not normalized_keyword:
        raise ValueError('Workspace name cannot be empty.')

    current_entries = list_workspace_entries()
    for entry in current_entries:
        if entry['normalized_keyword'] == normalized_keyword:
            raise ValueError('Workspace already exists.')

    saved_entries = [entry['user_input'] for entry in current_entries]
    saved_entries.append(clean_input)
    if not save_workspace_entries(saved_entries):
        raise ValueError('Failed to save workspace entries.')

    return {
        'workspace_name': clean_input,
        'user_input': clean_input,
        'normalized_keyword': normalized_keyword,
        'source': 'user-config',
    }


def remove_workspace_entry(user_input: str) -> bool:
    normalized_keyword = normalize_keyword(user_input)
    kept_entries = []
    removed = False
    for entry in list_workspace_entries():
        if entry['normalized_keyword'] == normalized_keyword:
            removed = True
            continue
        kept_entries.append(entry['user_input'])

    if removed:
        save_workspace_entries(kept_entries)
    return removed


def _build_workspace_name_map() -> Dict[int, str]:
    name_map: Dict[int, str] = {}
    for workspace in workspace_repository.list_workspaces():
        workspace_name = workspace.get('name_en') or workspace.get('name_zh') or f"Workspace {workspace.get('id')}"
        name_map[int(workspace['id'])] = str(workspace_name)
    return name_map


def _derive_website_runtime_keyword(rule: Dict[str, Any]) -> str:
    title_keyword = normalize_keyword(str(rule.get('title_keyword') or ''))
    if title_keyword:
        return title_keyword

    normalized_domain = normalize_keyword(str(rule.get('normalized_domain') or ''))
    if normalized_domain == 'scholar.google.com':
        return 'google scholar'
    if normalized_domain:
        return normalized_domain.split('.')[0]

    return normalize_keyword(str(rule.get('user_input') or ''))


def _load_sqlite_rules() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    workspace_repository.ensure_db_initialized()
    enabled_rules = workspace_repository.get_enabled_matching_rules()
    workspace_name_map = _build_workspace_name_map()

    app_rules: List[Dict[str, Any]] = []
    for rule in enabled_rules.get('apps', []):
        workspace_id = int(rule.get('workspace_id', 0) or 0)
        user_input = str(rule.get('user_input') or '').strip()
        aliases = expand_app_aliases(rule.get('normalized_name') or user_input)
        app_rules.append({
            'rule_type': 'app',
            'workspace_name': workspace_name_map.get(workspace_id, f'Workspace {workspace_id}'),
            'user_input': user_input,
            'aliases': aliases,
            'source': 'sqlite-app',
        })

    web_rules: List[Dict[str, Any]] = []
    for rule in enabled_rules.get('websites', []):
        workspace_id = int(rule.get('workspace_id', 0) or 0)
        user_input = str(rule.get('user_input') or '').strip()
        runtime_keyword = _derive_website_runtime_keyword(rule)
        aliases = expand_website_aliases(runtime_keyword)
        web_rules.append({
            'rule_type': 'web',
            'workspace_name': workspace_name_map.get(workspace_id, f'Workspace {workspace_id}'),
            'user_input': user_input,
            'runtime_keyword': runtime_keyword,
            'aliases': aliases,
            'source': 'sqlite-website',
        })

    return app_rules, web_rules


def _is_likely_website_entry(user_input: str) -> bool:
    normalized = normalize_keyword(user_input)
    website_keywords = {'overleaf', 'scholar', 'google scholar', 'chatgpt'}
    return (
        normalized in website_keywords
        or normalized.startswith('http://')
        or normalized.startswith('https://')
        or '.com' in normalized
        or '.org' in normalized
        or '.net' in normalized
    )


def _load_user_config_rules() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    app_rules: List[Dict[str, Any]] = []
    web_rules: List[Dict[str, Any]] = []

    for user_input in load_workspace_entries():
        normalized = normalize_keyword(user_input)
        if not normalized:
            continue

        if _is_likely_website_entry(user_input):
            runtime_keyword = 'google scholar' if normalized == 'scholar' else normalized
            web_rules.append({
                'rule_type': 'web',
                'workspace_name': user_input,
                'user_input': user_input,
                'runtime_keyword': runtime_keyword,
                'aliases': expand_website_aliases(runtime_keyword),
                'source': 'user-config-web',
            })
        else:
            app_rules.append({
                'rule_type': 'app',
                'workspace_name': user_input,
                'user_input': user_input,
                'aliases': expand_app_aliases(normalized),
                'source': 'user-config-app',
            })

    return app_rules, web_rules


def _merge_rules(
    sqlite_rules: List[Dict[str, Any]],
    user_rules: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    merged = list(sqlite_rules)
    seen = {
        (rule['rule_type'], normalize_keyword(rule['user_input']))
        for rule in sqlite_rules
    }

    for rule in user_rules:
        key = (rule['rule_type'], normalize_keyword(rule['user_input']))
        if key not in seen:
            seen.add(key)
            merged.append(rule)

    return merged


def _print_loaded_rules(app_rules: List[Dict[str, Any]], web_rules: List[Dict[str, Any]]) -> None:
    _log_line('Loaded SQLite Rules:')
    if not app_rules and not web_rules:
        _log_line('- (no enabled sqlite rules found)')
        return

    for rule in app_rules:
        _log_line(
            f"- [APP] {rule['workspace_name']} | user_input={rule['user_input']} | aliases={rule['aliases']}"
        )

    for rule in web_rules:
        _log_line(
            f"- [WEB] {rule['workspace_name']} | user_input={rule['user_input']} | "
            f"runtime_keyword={rule['runtime_keyword']} | aliases={rule['aliases']}"
        )


def _print_rule_check(rule: Dict[str, Any], details: Dict[str, Any]) -> None:
    _log_line(f"Checking rule: {rule['user_input']}")
    _log_line(f"- rule type: {rule['rule_type']}")
    _log_line(f"- workspace name: {rule['workspace_name']}")
    _log_line(f"- process match: {details['process_match']}")
    _log_line(f"- title match: {details['title_match']}")
    _log_line(f"- final match: {details['final_match']}")


def _is_browser_process(process_name: Optional[str], window_title: Optional[str]) -> bool:
    normalized_process_name = normalize_keyword(process_name or '')
    if normalized_process_name in _BROWSER_PROCESSES:
        return True

    for alias in _BROWSER_PROCESS_ALIASES:
        if alias_matches_text(alias, process_name):
            return True

    # Fallback for browser windows when process name is unusual but the title clearly
    # comes from a browser tab or browser shell.
    for alias in ['google chrome', 'microsoft edge', 'firefox', 'brave', 'opera']:
        if alias_matches_text(alias, window_title):
            return True

    return False


def get_runtime_log_path() -> str:
    return _RUNTIME_LOG_PATH


def reset_runtime_log() -> None:
    os.makedirs(_DATA_DIR, exist_ok=True)
    with open(_RUNTIME_LOG_PATH, 'w', encoding='utf-8') as log_file:
        log_file.write('')


def _append_runtime_log(message: str) -> None:
    os.makedirs(_DATA_DIR, exist_ok=True)
    with open(_RUNTIME_LOG_PATH, 'a', encoding='utf-8') as log_file:
        log_file.write(message + '\n')


def _log_line(message: str = '') -> None:
    print(message)
    _append_runtime_log(message)


def _log_session_header() -> None:
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    _append_runtime_log(f'[{timestamp}] Runtime matching cycle')


def detect_working_state_from_workspace() -> bool:
    hwnd, current_window_title, pid, current_process_name = activity_detector.get_active_window_info(debug=True)
    sqlite_app_rules, sqlite_web_rules = _load_sqlite_rules()
    user_app_rules, user_web_rules = _load_user_config_rules()
    app_rules = _merge_rules(sqlite_app_rules, user_app_rules)
    web_rules = _merge_rules(sqlite_web_rules, user_web_rules)

    _log_session_header()
    _log_line('----------------------------------------')
    _log_line(f'HWND         : {hwnd}')
    _log_line(f'PID          : {pid}')
    _log_line(f'Process Name : {current_process_name or ""}')
    _log_line(f'Window Title : {current_window_title or ""}')
    _log_line()

    _print_loaded_rules(app_rules, web_rules)
    _log_line()

    matched_by: Optional[str] = None

    for rule in app_rules:
        details = analyze_rule_match(
            aliases=rule['aliases'],
            process_name=current_process_name,
            window_title=current_window_title,
            check_process=True,
            check_title=True,
        )
        _print_rule_check(rule, details)
        if details['final_match']:
            matched_by = (
                f"{rule['user_input']} "
                f"(rule_type=app, alias={details['matched_alias']}, field={details['matched_field']}, "
                f"workspace={rule['workspace_name']})"
            )
            _log_line(f'Matched by: {matched_by}')
            _log_line('Final State: Working')
            _log_line('----------------------------------------')
            return True
        _log_line()

    is_browser_window = _is_browser_process(current_process_name, current_window_title)
    _log_line(f'Browser Window: {is_browser_window}')
    _log_line()

    if not is_browser_window:
        for rule in web_rules:
            details = {
                'process_match': False,
                'title_match': False,
                'final_match': False,
            }
            _print_rule_check(rule, details)
            _log_line("- skipped: current process is not a supported browser")
            _log_line()

        _log_line('Matched by: None')
        _log_line('Final State: Resting')
        _log_line('----------------------------------------')
        return False

    for rule in web_rules:
        details = analyze_rule_match(
            aliases=rule['aliases'],
            process_name=current_process_name,
            window_title=current_window_title,
            check_process=False,
            check_title=True,
        )
        _print_rule_check(rule, details)
        if details['final_match']:
            matched_by = (
                f"{rule['user_input']} "
                f"(rule_type=web, alias={details['matched_alias']}, field={details['matched_field']}, "
                f"workspace={rule['workspace_name']})"
            )
            _log_line(f'Matched by: {matched_by}')
            _log_line('Final State: Working')
            _log_line('----------------------------------------')
            return True
        _log_line()

    _log_line('Matched by: None')
    _log_line('Final State: Resting')
    _log_line('----------------------------------------')
    return False


def detect_working_state() -> bool:
    return detect_working_state_from_workspace()
