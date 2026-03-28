"""Application bootstrap helpers for normal and debug runs."""
from __future__ import annotations

import sys
import traceback

import config
from PySide6.QtWidgets import QApplication

from core.workspace_runtime import reset_runtime_log, get_runtime_log_path
from ui.main_window import MainWindow


def configure_runtime(
    debug_mode: bool,
    time_scale: int,
    fake_hour: int | None = None,
    fake_start_hour: int | None = None,
    fake_start_minute: int | None = None,
) -> None:
    config.DEBUG_MODE = debug_mode
    config.TIME_SCALE = time_scale
    config.FAKE_HOUR = fake_hour
    config.FAKE_START_HOUR = fake_start_hour
    config.FAKE_START_MINUTE = fake_start_minute


def run_application(
    debug_mode: bool = False,
    time_scale: int = 1,
    fake_hour: int | None = None,
    fake_start_hour: int | None = None,
    fake_start_minute: int | None = None,
) -> None:
    try:
        configure_runtime(
            debug_mode=debug_mode,
            time_scale=time_scale,
            fake_hour=fake_hour,
            fake_start_hour=fake_start_hour,
            fake_start_minute=fake_start_minute,
        )
        reset_runtime_log()

        if debug_mode:
            print('Running in debug mode')
        else:
            print('Running in normal mode')
        print(f'Time scale = {time_scale}')
        if debug_mode:
            print(f'Debug simulated start = {fake_start_hour:02d}:{fake_start_minute:02d}')
        print(f'Runtime log = {get_runtime_log_path()}')

        app = QApplication(sys.argv)
        win = MainWindow()
        win.show()

        ret = app.exec()
        print('app.exec() returned', ret)
        sys.exit(ret)
    except Exception:
        print('Startup failed with exception:')
        traceback.print_exc()
