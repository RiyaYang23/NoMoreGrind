"""Main application window for NoMoreGrind."""
from __future__ import annotations

import os
import sys
import time
from datetime import datetime

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import config
from core.reminder_engine import ReminderEngine
from core.settings_service import SettingsService
from core.time_tracker import TimeTracker
from core.workspace_runtime import detect_working_state, get_runtime_log_path
from ui.strong_alert_window import StrongAlertWindow

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        print('MainWindow: constructing')

        self.ws_win = None
        self.settings = SettingsService()
        self.tracker = TimeTracker()
        self.reminder_engine = ReminderEngine()
        self.monitoring_active = False
        self._popup_queue: list[dict] = []
        self._popup_active = False
        self._last_tick = time.time()
        self._last_reported_state = self.tracker.current_state
        self._simulated_timestamp = self._build_initial_simulated_timestamp()
        self._current_hour = datetime.fromtimestamp(self._simulated_timestamp).hour

        saved = str(self.settings.get('language', 'en'))
        self.lang = saved if saved in ('en', 'zh') else 'en'

        self.setWindowTitle('NoMoreGrind')
        self.setMinimumSize(700, 420)

        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        top_bar = QHBoxLayout()
        root.addLayout(top_bar)

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(['English', '中文'])
        self.lang_combo.setCurrentIndex(0 if self.lang == 'en' else 1)
        self.lang_combo.currentIndexChanged.connect(self.on_language_changed)
        self.lang_combo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        top_bar.addWidget(self.lang_combo, 0, Qt.AlignLeft)

        self.title_label = QLabel('NoMoreGrind')
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setFont(QFont('', 14, QFont.Bold))
        top_bar.addWidget(self.title_label, 1)

        self.status_label = QLabel('Resting')
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.status_label.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        top_bar.addWidget(self.status_label, 0)

        center = QVBoxLayout()
        center.setSpacing(6)
        root.addLayout(center, 1)

        self.work_time_label = QLabel('00:00:00')
        self.work_time_label.setAlignment(Qt.AlignCenter)
        self.work_time_label.setFont(QFont('Courier', 48, QFont.Bold))
        center.addWidget(self.work_time_label)

        meta_row = QHBoxLayout()
        center.addLayout(meta_row)

        self.rest_label = QLabel('Rest: 00:00:00')
        self.rest_label.setAlignment(Qt.AlignCenter)
        meta_row.addWidget(self.rest_label)

        self.mode_label = QLabel('Mode: Day')
        self.mode_label.setAlignment(Qt.AlignCenter)
        meta_row.addWidget(self.mode_label)

        btn_row = QHBoxLayout()
        root.addLayout(btn_row)

        self.start_btn = QPushButton('Start Monitoring')
        self.start_btn.setMinimumWidth(160)
        self.start_btn.clicked.connect(self.toggle_monitoring)
        btn_row.addWidget(self.start_btn, 0, Qt.AlignLeft)

        self.workspace_btn = QPushButton('Workspace Settings')
        self.workspace_btn.setMinimumWidth(160)
        self.workspace_btn.clicked.connect(self.open_workspace_settings)
        btn_row.addWidget(self.workspace_btn, 0, Qt.AlignRight)

        self.monitor_timer = QTimer(self)
        self.monitor_timer.setInterval(1000)
        self.monitor_timer.timeout.connect(self._monitor_tick)

        self.update_texts()

    def _build_initial_simulated_timestamp(self) -> float:
        now = datetime.now()
        if getattr(config, 'DEBUG_MODE', False):
            start_hour = getattr(config, 'FAKE_START_HOUR', None)
            start_minute = getattr(config, 'FAKE_START_MINUTE', None)
            if start_hour is not None and start_minute is not None:
                return now.replace(
                    hour=int(start_hour) % 24,
                    minute=int(start_minute) % 60,
                    second=0,
                    microsecond=0,
                ).timestamp()
        return now.timestamp()

    def _log_runtime(self, message: str) -> None:
        print(message)
        with open(get_runtime_log_path(), 'a', encoding='utf-8') as file:
            file.write(message + '\n')

    def on_language_changed(self, index: int) -> None:
        self.lang = 'en' if index == 0 else 'zh'
        try:
            self.settings.set('language', self.lang)
        except Exception:
            pass
        self.update_texts()

    def update_texts(self) -> None:
        if self.lang == 'zh':
            self.setWindowTitle('别卷了')
            self.title_label.setText('别卷了')
            self.workspace_btn.setText('工作区设置')
        else:
            self.setWindowTitle('NoMoreGrind')
            self.title_label.setText('NoMoreGrind')
            self.workspace_btn.setText('Workspace Settings')

        self._update_monitor_button_text()
        self._refresh_timer_labels()

    def open_workspace_settings(self) -> None:
        try:
            if self.ws_win is not None:
                self.ws_win.show()
                self.ws_win.raise_()
                self.ws_win.activateWindow()
                return

            from ui.workspace_window import WorkspaceWindow

            self.ws_win = WorkspaceWindow()
            self.ws_win.destroyed.connect(self._clear_workspace_window_ref)
            self.ws_win.show()
        except Exception as exc:
            print('Failed to open WorkspaceWindow:', exc)

    def _clear_workspace_window_ref(self) -> None:
        self.ws_win = None

    def toggle_monitoring(self) -> None:
        self.monitoring_active = not self.monitoring_active
        self._last_tick = time.time()

        if self.monitoring_active:
            print('Monitoring: started')
            self.monitor_timer.start()
        else:
            print('Monitoring: stopped')
            self.monitor_timer.stop()

        self._update_monitor_button_text()

    def _update_monitor_button_text(self) -> None:
        if self.lang == 'zh':
            self.start_btn.setText('停止监控' if self.monitoring_active else '开始监控')
        else:
            self.start_btn.setText('Stop Monitoring' if self.monitoring_active else 'Start Monitoring')

    def _monitor_tick(self) -> None:
        now = time.time()
        real_delta = max(0.0, now - self._last_tick)
        self._last_tick = now

        scale = getattr(config, 'TIME_SCALE', 1) if getattr(config, 'DEBUG_MODE', False) else 1
        self._simulated_timestamp += real_delta * scale
        self._current_hour = datetime.fromtimestamp(self._simulated_timestamp).hour

        is_working = detect_working_state()
        if not is_working and self._is_nomoregrind_window_active():
            is_working = True

        self.tracker.update(is_working, real_delta, hour=self._current_hour)
        self._refresh_timer_labels()

        reminder_result = self.reminder_engine.evaluate(
            sim_time=self._simulated_timestamp,
            tracker=self.tracker,
            hour=self._current_hour,
            language=self.lang,
        )

        for line in reminder_result.get('logs', []):
            self._log_runtime(line)

        fullscreen_event = reminder_result.get('fullscreen_event')
        if fullscreen_event is not None:
            self._popup_queue.clear()
            self._popup_active = False
            self._show_fullscreen_event(fullscreen_event)
        else:
            notifications = reminder_result.get('notifications', [])
            if notifications:
                self._enqueue_reminders(notifications)

        decision_event = reminder_result.get('decision_event')
        if decision_event is not None and fullscreen_event is None:
            self._show_late_night_decision(decision_event)

        if self.tracker.current_state != self._last_reported_state:
            print(f'Monitoring: state changed to {self.tracker.current_state}')
            self._last_reported_state = self.tracker.current_state

    def _enqueue_reminders(self, events: list[dict]) -> None:
        existing = {
            (event['event_type'], event['title'], event['message'])
            for event in self._popup_queue
        }
        for event in events:
            key = (event['event_type'], event['title'], event['message'])
            if key not in existing:
                existing.add(key)
                self._popup_queue.append(event)

        if not self._popup_active:
            self._show_next_reminder_popup()

    def _show_next_reminder_popup(self) -> None:
        if not self._popup_queue:
            self._popup_active = False
            return

        self._popup_active = True
        event = self._popup_queue.pop(0)
        self._show_reminder_popup(event)
        delay_ms = self.reminder_engine.get_popup_delay_ms()
        QTimer.singleShot(delay_ms, self._show_next_reminder_popup)

    def _show_reminder_popup(self, event: dict) -> None:
        box = QMessageBox(None)
        box.setWindowTitle(event['title'])
        box.setText(event['message'])
        box.setIcon(QMessageBox.Warning if event.get('severity') == 'warning' else QMessageBox.Information)
        box.setStandardButtons(QMessageBox.Ok)
        box.setWindowModality(Qt.ApplicationModal)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        box.setWindowFlag(Qt.WindowTitleHint, True)
        box.setWindowFlag(Qt.WindowCloseButtonHint, True)
        box.setWindowFlag(Qt.Dialog, True)
        box.show()
        box.raise_()
        box.activateWindow()
        QApplication.alert(box)
        box.exec()

    def _show_fullscreen_event(self, event: dict) -> None:
        button_labels = {
            'ok': 'OK' if self.lang == 'en' else '确定',
        }
        window = StrongAlertWindow(event, button_labels=button_labels)
        window.show_and_wait()

    def _show_late_night_decision(self, event: dict) -> None:
        box = QMessageBox(None)
        box.setWindowTitle(event['title'])
        box.setText(event['message'])
        box.setIcon(QMessageBox.Warning)
        box.setWindowModality(Qt.ApplicationModal)
        box.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        rest_button = box.addButton('Rest now' if self.lang == 'en' else '立刻休息', QMessageBox.AcceptRole)
        delay_button = box.addButton('Delay 10 minutes' if self.lang == 'en' else '延迟10分钟', QMessageBox.ActionRole)
        ignore_button = box.addButton('Ignore today' if self.lang == 'en' else '今天忽略', QMessageBox.DestructiveRole)

        box.exec()
        clicked = box.clickedButton()

        if clicked is rest_button:
            action = 'rest_now'
        elif clicked is delay_button:
            action = 'delay_10_min'
        else:
            action = 'ignore_today'

        logs = self.reminder_engine.handle_late_night_decision(action, self._simulated_timestamp)
        for line in logs:
            self._log_runtime(line)

        if action == 'delay_10_min':
            warning_box = QMessageBox(None)
            warning_box.setWindowTitle(event['title'])
            warning_box.setText('If you keep going, your health risk will get much worse!' if self.lang == 'en' else '再熬就要猝死了！！！')
            warning_box.setIcon(QMessageBox.Warning)
            warning_box.setWindowModality(Qt.ApplicationModal)
            warning_box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            warning_box.exec()

    def _is_nomoregrind_window_active(self) -> bool:
        active_window = QApplication.activeWindow()
        if active_window is None:
            return False

        if active_window is self:
            return True

        if self.ws_win is not None and active_window is self.ws_win:
            return True

        active_title = (active_window.windowTitle() or '').lower()
        return 'nomoregrind' in active_title or '别卷了' in active_title

    def _refresh_timer_labels(self) -> None:
        times = self.tracker.format_times()
        is_day = 7 <= self._current_hour <= 22

        self.work_time_label.setText(
            f"{times['work_h']:02d}:{times['work_m']:02d}:{times['work_s']:02d}"
        )

        if self.lang == 'zh':
            self.rest_label.setText(
                f"休息: {times['rest_h']:02d}:{times['rest_m']:02d}:{times['rest_s']:02d}"
            )
            self.mode_label.setText(f"模式: {'白天' if is_day else '夜间'}")
            self.status_label.setText('工作中' if self.tracker.current_state == 'Working' else '休息中')
        else:
            self.rest_label.setText(
                f"Rest: {times['rest_h']:02d}:{times['rest_m']:02d}:{times['rest_s']:02d}"
            )
            self.mode_label.setText(f"Mode: {'Day' if is_day else 'Night'}")
            self.status_label.setText(self.tracker.current_state)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
