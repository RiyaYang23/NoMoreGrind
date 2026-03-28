"""Reminder engine for day/night reminders, recovery mode and extreme late-night mode."""
from __future__ import annotations

import random
import config

from datetime import datetime
from typing import Any, Dict, List

from core import messages


PRIORITY = {
    'stand': 1,
    'water': 2,
    'meal_lunch': 2,
    'meal_dinner': 2,
    'rest': 3,
    'strong': 4,
    'late_night_warning': 4,
}

DISPLAY_ORDER = {
    'rest': 0,
    'meal_lunch': 1,
    'meal_dinner': 1,
    'water': 2,
    'stand': 3,
}


class ReminderEngine:
    def __init__(self) -> None:
        self.last_trigger_time: Dict[str, float] = {}
        self.last_meal_day: Dict[str, int] = {'lunch': -1, 'dinner': -1}
        self.previous_state: str = 'Resting'
        self.recovery_mode_active: bool = False
        self.strong_alert_triggered_at: float | None = None
        self.last_left_workspace_time: float | None = None
        self.ignore_today_for_extreme_mode: bool = False
        self._ignore_today_day: int | None = None
        self.delay_until: float | None = None
        self.last_extreme_warning_day: int | None = None
        self.last_decision_prompt_at: float | None = None

    def _day_index(self, sim_time: float) -> int:
        return int(sim_time) // 86400

    def _titles(self, event_type: str, language: str) -> str:
        titles = {
            'stand': {'en': 'Stand Reminder', 'zh': '站立提醒'},
            'water': {'en': 'Drink Water Reminder', 'zh': '喝水提醒'},
            'rest': {'en': 'Rest Reminder', 'zh': '休息提醒'},
            'strong': {'en': 'Strong Alert', 'zh': '强提醒'},
            'meal_lunch': {'en': 'Meal Reminder', 'zh': '吃饭提醒'},
            'meal_dinner': {'en': 'Meal Reminder', 'zh': '吃饭提醒'},
            'late_night_warning': {'en': 'Extreme Late-Night Warning', 'zh': '极限熬夜警告'},
            'late_night_decision': {'en': 'Extreme Late-Night Warning', 'zh': '极限熬夜警告'},
        }
        item = titles.get(event_type, {'en': event_type, 'zh': event_type})
        return item.get(language, item['en'])

    def _build_event(
        self,
        key: str,
        event_type: str,
        language: str,
        fullscreen: bool = False,
        severity: str = 'info',
        buttons: List[str] | None = None,
    ) -> Dict[str, Any]:
        return {
            'event_type': event_type,
            'title': self._titles(event_type, language),
            'message': messages.get_message(key, language),
            'priority': PRIORITY.get(event_type, 0),
            'requires_popup': True,
            'severity': severity,
            'fullscreen': fullscreen,
            'buttons': buttons or ['ok'],
        }

    def _can_trigger(self, key: str, sim_time: float, interval_seconds: float) -> bool:
        last_time = self.last_trigger_time.get(key)
        return last_time is None or sim_time - last_time >= interval_seconds

    def _mark_triggered(self, key: str, sim_time: float) -> None:
        self.last_trigger_time[key] = sim_time

    def get_popup_delay_ms(self) -> int:
        delay_seconds = random.uniform(60, 120)
        if getattr(config, 'DEBUG_MODE', False):
            delay_seconds = delay_seconds / max(1, getattr(config, 'TIME_SCALE', 1))
        return max(50, int(delay_seconds * 1000))

    def handle_late_night_decision(self, action: str, sim_time: float) -> List[str]:
        logs: List[str] = []
        if action == 'rest_now':
            logs.append('Late-night decision: Rest now')
            self.recovery_mode_active = True
            self.strong_alert_triggered_at = sim_time
            self.delay_until = None
        elif action == 'delay_10_min':
            self.delay_until = sim_time + 600
            self.last_decision_prompt_at = sim_time
            logs.append('Late-night decision: Delay 10 minutes')
        elif action == 'ignore_today':
            self.ignore_today_for_extreme_mode = True
            self._ignore_today_day = self._day_index(sim_time)
            self.delay_until = None
            logs.append('Late-night decision: Ignore today')
        return logs

    def _sync_state(self, sim_time: float, tracker: Any, logs: List[str]) -> None:
        current_state = tracker.current_state

        if self._ignore_today_day is not None and self._ignore_today_day != self._day_index(sim_time):
            self.ignore_today_for_extreme_mode = False
            self._ignore_today_day = None

        if self.previous_state == 'Working' and current_state == 'Resting':
            self.last_left_workspace_time = sim_time
            logs.append('User left workspace')

        if self.recovery_mode_active and tracker.rest_time_seconds >= 3600:
            self.recovery_mode_active = False
            self.strong_alert_triggered_at = None
            logs.append('Recovery completed')

        self.previous_state = current_state

    def _collect_day_mode_regulars(self, sim_time: float, wt: float, language: str) -> List[Dict[str, Any]]:
        triggers: List[Dict[str, Any]] = []

        if wt >= 3600 and self._can_trigger('stand', sim_time, 3600):
            triggers.append(self._build_event('stand_reminder', 'stand', language))
        if wt >= 7200 and self._can_trigger('water', sim_time, 7200):
            triggers.append(self._build_event('water_reminder', 'water', language))
        if wt >= 10800 and self._can_trigger('rest_day', sim_time, 10800):
            triggers.append(self._build_event('rest_reminder', 'rest', language))

        return triggers

    def _collect_night_mode_regulars(self, sim_time: float, wt: float, language: str) -> List[Dict[str, Any]]:
        triggers: List[Dict[str, Any]] = []
        if wt >= 3600 and self._can_trigger('rest_night', sim_time, 3600):
            triggers.append(self._build_event('rest_reminder', 'rest', language))
        return triggers

    def _collect_meal_reminders(self, sim_time: float, hour: int, rt: float, language: str) -> List[Dict[str, Any]]:
        triggers: List[Dict[str, Any]] = []
        day_idx = self._day_index(sim_time)
        if hour == 12 and rt < 1800 and self.last_meal_day['lunch'] != day_idx:
            triggers.append(self._build_event('lunch_reminder', 'meal_lunch', language))
        if hour == 18 and rt < 1800 and self.last_meal_day['dinner'] != day_idx:
            triggers.append(self._build_event('dinner_reminder', 'meal_dinner', language))
        return triggers

    def _record_regular_triggers(self, triggers: List[Dict[str, Any]], sim_time: float) -> None:
        for event in triggers:
            event_type = event['event_type']
            if event_type == 'stand':
                self._mark_triggered('stand', sim_time)
            elif event_type == 'water':
                self._mark_triggered('water', sim_time)
            elif event_type == 'rest':
                self._mark_triggered('rest_day', sim_time)
                self._mark_triggered('rest_night', sim_time)
            elif event_type == 'meal_lunch':
                self.last_meal_day['lunch'] = self._day_index(sim_time)
            elif event_type == 'meal_dinner':
                self.last_meal_day['dinner'] = self._day_index(sim_time)

    def evaluate(self, sim_time: float, tracker: Any, hour: int, language: str) -> Dict[str, Any]:
        """Return structured reminder actions for the current tick."""
        logs: List[str] = []
        notifications: List[Dict[str, Any]] = []
        fullscreen_event: Dict[str, Any] | None = None
        decision_event: Dict[str, Any] | None = None

        self._sync_state(sim_time, tracker, logs)

        dt = datetime.fromtimestamp(sim_time)
        minute = dt.minute
        current_state = tracker.current_state
        wt = tracker.work_time_seconds
        rt = tracker.rest_time_seconds
        day_idx = self._day_index(sim_time)
        mode = 'Day' if 7 <= hour <= 22 else 'Night'

        if hour == 3 and self.last_extreme_warning_day != day_idx:
            fullscreen_event = self._build_event(
                'late_night_warning',
                'late_night_warning',
                language,
                fullscreen=True,
                severity='warning',
            )
            self.last_extreme_warning_day = day_idx
            logs.append('03:00 extreme mode triggered')

        decision_due = False
        if hour == 3 and minute >= 10 and not self.ignore_today_for_extreme_mode:
            if self.delay_until is not None:
                decision_due = sim_time >= self.delay_until
            elif self.last_decision_prompt_at is None:
                decision_due = True

        if decision_due:
            decision_event = self._build_event(
                'late_night_decision',
                'late_night_decision',
                language,
                fullscreen=False,
                severity='warning',
                buttons=['rest_now', 'delay_10_min', 'ignore_today'],
            )
            self.last_decision_prompt_at = sim_time
            self.delay_until = None
            logs.append('03:10 decision popup shown')

        if self.recovery_mode_active and current_state == 'Working' and rt < 3600:
            if self.last_left_workspace_time is not None:
                fullscreen_event = self._build_event(
                    'recovery_not_finished',
                    'strong',
                    language,
                    fullscreen=True,
                    severity='warning',
                )
                self.strong_alert_triggered_at = sim_time
                self.last_left_workspace_time = None
                logs.append('User returned before 1-hour recovery completed')

        if (
            self.recovery_mode_active
            and current_state == 'Working'
            and self.strong_alert_triggered_at is not None
            and sim_time - self.strong_alert_triggered_at >= 300
            and self._can_trigger('strong_repeat', sim_time, 300)
        ):
            fullscreen_event = self._build_event(
                'strong_alert_repeat',
                'strong',
                language,
                fullscreen=True,
                severity='warning',
            )
            self._mark_triggered('strong_repeat', sim_time)
            logs.append('User failed to leave within 5 minutes')

        if current_state == 'Working':
            if mode == 'Day' and wt >= 14400 and self._can_trigger('strong_day', sim_time, 14400):
                fullscreen_event = self._build_event(
                    'strong_alert',
                    'strong',
                    language,
                    fullscreen=True,
                    severity='warning',
                )
                self._mark_triggered('strong_day', sim_time)
                self.recovery_mode_active = True
                self.strong_alert_triggered_at = sim_time
                logs.append('Strong alert entered (day mode)')
            elif mode == 'Night' and wt >= 7200 and self._can_trigger('strong_night', sim_time, 7200):
                fullscreen_event = self._build_event(
                    'strong_alert',
                    'strong',
                    language,
                    fullscreen=True,
                    severity='warning',
                )
                self._mark_triggered('strong_night', sim_time)
                self.recovery_mode_active = True
                self.strong_alert_triggered_at = sim_time
                logs.append('Strong alert entered (night mode)')

        if fullscreen_event is not None:
            logs.append(f"Reminder triggered: {fullscreen_event['event_type']}")
            return {
                'notifications': [],
                'fullscreen_event': fullscreen_event,
                'decision_event': decision_event,
                'logs': logs,
            }

        if current_state == 'Working':
            if mode == 'Day' and wt < 14400:
                notifications.extend(self._collect_day_mode_regulars(sim_time, wt, language))
            elif mode == 'Night' and wt < 7200:
                notifications.extend(self._collect_night_mode_regulars(sim_time, wt, language))

        notifications.extend(self._collect_meal_reminders(sim_time, hour, rt, language))

        notifications.sort(
            key=lambda event: (DISPLAY_ORDER.get(event['event_type'], 99), -event['priority'])
        )

        if notifications:
            self._record_regular_triggers(notifications, sim_time)
            for event in notifications:
                logs.append(f"Reminder triggered: {event['event_type']}")

        return {
            'notifications': notifications,
            'fullscreen_event': None,
            'decision_event': decision_event,
            'logs': logs,
        }
