"""Minimal workspace management logic for UI layer.

This file contains functions that the UI can call to manage workspaces.
It does not implement a full PySide6 GUI here - just the logic hooks
that connect UI widgets to the repository layer.
"""
from __future__ import annotations

from typing import List, Dict, Any
from core import workspace_repository


def create_workspace(name_zh: str, name_en: str) -> Dict[str, Any]:
    wid = workspace_repository.create_workspace(name_zh, name_en)
    return {'id': wid, 'name_zh': name_zh, 'name_en': name_en}


def get_workspaces() -> List[Dict[str, Any]]:
    return workspace_repository.list_workspaces()


def add_app_to_workspace(workspace_id: int, app_input: str) -> Dict[str, Any]:
    return workspace_repository.add_app(workspace_id, app_input)


def list_apps(workspace_id: int) -> List[Dict[str, Any]]:
    return workspace_repository.list_apps(workspace_id)


def add_website_to_workspace(workspace_id: int, url: str) -> Dict[str, Any]:
    return workspace_repository.add_website(workspace_id, url)


def list_websites(workspace_id: int) -> List[Dict[str, Any]]:
    return workspace_repository.list_websites(workspace_id)
