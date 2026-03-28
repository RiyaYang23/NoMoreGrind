"""Fullscreen strong alert dialog for high-priority reminders."""
from __future__ import annotations

from typing import Dict

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class StrongAlertWindow(QDialog):
    def __init__(self, event: Dict[str, object], button_labels: Dict[str, str] | None = None) -> None:
        super().__init__(None)
        self.selected_action = 'ok'
        self._button_labels = button_labels or {}

        self.setWindowTitle(str(event.get('title', 'Alert')))
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setWindowModality(Qt.ApplicationModal)
        self.setStyleSheet(
            """
            QDialog { background-color: #190000; }
            QLabel#title { color: #ffdddd; font-size: 28px; font-weight: bold; }
            QLabel#message { color: #fff0f0; font-size: 20px; }
            QPushButton {
                min-width: 180px;
                min-height: 56px;
                font-size: 18px;
                font-weight: bold;
                background-color: #c62828;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 12px 18px;
            }
            QPushButton:hover { background-color: #e53935; }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(80, 80, 80, 80)
        root.setSpacing(32)

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(24)
        root.addWidget(container, 1)

        title_label = QLabel(str(event.get('title', 'Alert')))
        title_label.setObjectName('title')
        title_label.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(title_label)

        message_label = QLabel(str(event.get('message', '')))
        message_label.setObjectName('message')
        message_label.setWordWrap(True)
        message_label.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(message_label)

        button_row = QHBoxLayout()
        button_row.setSpacing(16)
        container_layout.addLayout(button_row)

        for action in event.get('buttons', ['ok']):
            action_text = self._button_labels.get(str(action), str(action))
            button = QPushButton(action_text)
            button.clicked.connect(lambda _checked=False, a=str(action): self._choose_action(a))
            button_row.addWidget(button)

    def _choose_action(self, action: str) -> None:
        self.selected_action = action
        self.accept()

    def show_and_wait(self) -> str:
        self.showFullScreen()
        self.raise_()
        self.activateWindow()
        self.exec()
        return self.selected_action
