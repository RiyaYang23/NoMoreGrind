"""Bilingual messages for reminders."""
from __future__ import annotations


MESSAGES = {
    'stand_reminder': {
        'en': 'Time to stand up and stretch.',
        'zh': '该站起来活动一下了。',
    },
    'water_reminder': {
        'en': 'Time to drink some water.',
        'zh': '该喝水了。',
    },
    'rest_reminder': {
        'en': 'You have been working for a long time. Please take a break.',
        'zh': '你已经连续工作很久了，请休息一下。',
    },
    'strong_alert': {
        'en': 'You have been working too long. Please stop now and rest.',
        'zh': '你已经连续工作太久了，请立刻停下来休息。',
    },
    'strong_alert_repeat': {
        'en': 'You still have not left the workspace. Please rest now.',
        'zh': '你还没有离开工作区，请现在立刻休息。',
    },
    'recovery_not_finished': {
        'en': 'Your rest time is not enough yet. Please continue resting.',
        'zh': '你的恢复休息时间还不够，请继续休息。',
    },
    'lunch_reminder': {
        'en': 'It is meal time. Stop grinding and eat something.',
        'zh': '吃饭了，别卷了！！',
    },
    'dinner_reminder': {
        'en': 'It is meal time. Stop grinding and eat something.',
        'zh': '吃饭了，别卷了！！',
    },
    'late_night_warning': {
        'en': 'It is very late now. Please save your work and prepare to rest within 10 minutes.',
        'zh': '现在已经非常晚了！请在10分钟内保存工作并准备休息。',
    },
    'late_night_decision': {
        'en': 'Choose what to do next.',
        'zh': '请选择接下来怎么做。',
    },
    'delay_warning': {
        'en': 'If you keep going, your health risk will get much worse!',
        'zh': '再熬就要猝死了！！！',
    },
}


def get_message(key: str, language: str = 'en') -> str:
    message = MESSAGES.get(key, {})
    return message.get(language, message.get('en', ''))
