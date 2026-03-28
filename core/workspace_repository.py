"""Repository/service layer for workspace operations.

This module provides high-level functions for creating workspaces and
managing apps/websites. It uses `core.database` and `core.normalizers`.
"""
from __future__ import annotations

from typing import Dict, Any, List, Optional
from core import database, normalizers


def ensure_db_initialized() -> None:
    database.init_db()


def create_workspace(name_zh: str, name_en: str) -> int:
    return database.create_workspace(name_zh=name_zh, name_en=name_en)


def list_workspaces() -> List[Dict[str, Any]]:
    return database.list_workspaces()


def rename_workspace(workspace_id: int, name_zh: str, name_en: str) -> None:
    database.rename_workspace(workspace_id, name_zh, name_en)


def enable_workspace(workspace_id: int, enabled: bool) -> None:
    database.update_workspace_enabled(workspace_id, 1 if enabled else 0)


def delete_workspace(workspace_id: int) -> None:
    database.delete_workspace(workspace_id)


def list_apps(workspace_id: int) -> List[Dict[str, Any]]:
    return database.list_workspace_apps(workspace_id)


def add_app(workspace_id: int, user_input: str) -> Dict[str, Any]:
    # validate and normalize
    norm = normalizers.normalize_app_input(user_input)
    # prevent duplicate normalized_name in same workspace
    existing = database.list_workspace_apps(workspace_id)
    for e in existing:
        if e['normalized_name'] == norm['normalized_name']:
            raise ValueError('App already exists in this workspace')

    aid = database.add_workspace_app(workspace_id, user_input, norm['normalized_name'], norm.get(
        'process_hint'), norm.get('title_hint'))
    return {'id': aid, 'workspace_id': workspace_id, **norm}


def delete_app(app_id: int) -> None:
    database.delete_workspace_app(app_id)


def list_websites(workspace_id: int) -> List[Dict[str, Any]]:
    return database.list_workspace_websites(workspace_id)


def add_website(workspace_id: int, user_input: str) -> Dict[str, Any]:
    norm = normalizers.normalize_website_input(user_input)
    # prevent duplicate domain in same workspace
    existing = database.list_workspace_websites(workspace_id)
    for e in existing:
        if e['normalized_domain'] == norm['normalized_domain']:
            raise ValueError('Website domain already exists in this workspace')

    wid = database.add_workspace_website(
        workspace_id, user_input, norm['normalized_domain'], norm.get('title_keyword'))
    return {'id': wid, 'workspace_id': workspace_id, **norm}


def delete_website(website_id: int) -> None:
    database.delete_workspace_website(website_id)


def get_enabled_matching_rules() -> Dict[str, List[Dict[str, Any]]]:
    return database.get_enabled_matching_rules()


def seed_defaults_if_empty() -> None:
    """Seed recommended default workspaces/apps/websites if DB empty."""
    ensure_db_initialized()
    wss = list_workspaces()
    if wss:
        return

    # Workspace 1: Coding
    coding_id = create_workspace('编程', 'Coding')
    add_app(coding_id, 'vscode')
    add_app(coding_id, 'pycharm')

    # Workspace 2: Paper Writing
    paper_id = create_workspace('论文', 'Paper Writing')
    add_website(paper_id, 'https://www.overleaf.com')
    add_website(paper_id, 'https://scholar.google.com')

    # Workspace 3: Office
    office_id = create_workspace('办公', 'Office Work')
    add_app(office_id, 'word')
    add_app(office_id, 'wps')
