"""Manage Recovery Mode state after a strong alert.

Recovery rules:
- Enter recovery mode when strong alert triggers.
- Recovery ends when rest_time_seconds >= 3600 (1 hour simulated).
- During recovery, periodic reminders are suppressed.
- If user is working within 5 minutes after a strong alert, trigger repeat strong.
- If user leaves and returns before recovery completes, trigger strong again.
"""
from __future__ import annotations

from typing import Optional
import config


class RecoveryManager:
    def __init__(self) -> None:
        self.in_recovery: bool = False
        # simulated timestamp when strong alert occurred
        self.strong_at: Optional[float] = None
        # if user chose 'delay' for late-night decision, we store delayed_until simulated ts
        self.delayed_until: Optional[float] = None

    def enter_recovery(self, sim_time: float) -> None:
        self.in_recovery = True
        self.strong_at = sim_time

    def exit_recovery(self) -> None:
        self.in_recovery = False
        self.strong_at = None

    def is_in_recovery(self) -> bool:
        return self.in_recovery

    def should_repeat_strong(self, sim_time: float, tracker_working_after_strong: bool) -> bool:
        """Decide whether to repeat strong alert based on 5 minute rule.

        `tracker_working_after_strong` means user is working now after a strong alert.
        """
        if not self.strong_at:
            return False
        # thresholds use simulated seconds; 5 minutes = 300s
        if tracker_working_after_strong:
            if sim_time - self.strong_at >= 300:
                return True
        return False

    def check_recovery_complete(self, rest_time_seconds: float) -> bool:
        # Recovery requires 1 hour simulated rest (3600s)
        if rest_time_seconds >= 3600:
            self.exit_recovery()
            return True
        return False

    def set_delayed_until(self, sim_time: float, seconds: float) -> None:
        self.delayed_until = sim_time + seconds

    def is_delayed(self, sim_time: float) -> bool:
        if self.delayed_until and sim_time < self.delayed_until:
            return True
        return False
