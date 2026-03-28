"""Simple workspace settings window with in-memory storage only."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from core import workspace_runtime


class WorkspaceWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        print("WorkspaceWindow: opened")

        self.setWindowTitle("Workspace Settings")
        self.setMinimumSize(420, 320)

        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        self.title_label = QLabel("Workspace Settings")
        root.addWidget(self.title_label)

        input_row = QHBoxLayout()
        root.addLayout(input_row)

        self.workspace_input = QLineEdit()
        self.workspace_input.setPlaceholderText("Workspace name")
        input_row.addWidget(self.workspace_input)

        self.add_button = QPushButton("Add Workspace")
        self.add_button.clicked.connect(self.add_workspace)
        input_row.addWidget(self.add_button)

        self.workspace_list = QListWidget()
        root.addWidget(self.workspace_list)

        self.delete_button = QPushButton("Delete Selected")
        self.delete_button.clicked.connect(self.delete_selected_workspace)
        root.addWidget(self.delete_button)

        self.refresh_workspace_list()

    def refresh_workspace_list(self) -> None:
        self.workspace_list.clear()
        for entry in workspace_runtime.list_workspace_entries():
            self.workspace_list.addItem(entry['user_input'])

    def add_workspace(self) -> None:
        name = self.workspace_input.text().strip()

        if not name:
            QMessageBox.warning(self, "Error", "Workspace name cannot be empty.")
            return

        try:
            workspace_runtime.add_workspace_entry(name)
        except ValueError as exc:
            QMessageBox.warning(self, "Error", str(exc))
            return

        self.refresh_workspace_list()
        self.workspace_input.clear()
        print(f'WorkspaceWindow: added workspace "{name}"')

    def delete_selected_workspace(self) -> None:
        item = self.workspace_list.currentItem()
        if item is None:
            return

        name = item.text()
        workspace_runtime.remove_workspace_entry(name)
        self.refresh_workspace_list()

        print(f'WorkspaceWindow: deleted workspace "{name}"')
