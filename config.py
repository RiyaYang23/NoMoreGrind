"""Configuration for NoMoreGrind Phase 1.

包含工作区匹配所需的进程名与窗口标题关键词。
用户可以在这里添加/修改要视为“工作”的进程或标题关键词。
"""

# 以进程名匹配（不区分大小写），例如 'Code.exe', 'pycharm64.exe'
WORKSPACE_PROCESSES = [
    'Code.exe',        # Visual Studio Code
    'pycharm64.exe',   # PyCharm
    'python.exe',      # Python interpreter / scripts
    'WPS.exe',         # WPS office
    'chrome.exe',      # Chrome 浏览器（若按标题匹配更精确可留空）
]

# 以窗口标题中的关键词匹配（不区分大小写）
TITLE_KEYWORDS = [
    'Overleaf',
    'paper',
    'Google Scholar',
    'Jupyter',
    'Visual Studio Code',
    'PyCharm',
]

# 用户空闲判定阈值（秒），7 分钟 = 420 秒
IDLE_THRESHOLD_SECONDS = 7 * 60

# 状态打印间隔（秒）
PRINT_INTERVAL_SECONDS = 2


# ---------------------------
# 匹配规则扩展配置
# ---------------------------
# 进程匹配模式: 'exact' | 'contains' | 'regex'
PROCESS_MATCH_MODE = 'exact'

# 窗口标题匹配模式: 'contains' | 'regex'
TITLE_MATCH_MODE = 'contains'

# 是否区分大小写（对 exact/contains 有效；regex 可在模式中使用 (?i)）
CASE_SENSITIVE_MATCH = False


# ---------------------------
# 日志/输出格式配置
# ---------------------------
# 日志格式字符串，支持字段: timestamp, state, idle, process, title
# 例如: "{timestamp} | {state} | {process} | {idle:.1f}s | {title}"
LOG_FORMAT = "{timestamp} | {state} | {process} | {idle:.1f}s | {title}"

# 是否在每行日志前包含时间戳
INCLUDE_TIMESTAMP = True

# 时间戳格式（strftime 风格）
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"

# 是否将日志同时写入文件
LOG_TO_FILE = False

# 日志文件路径（相对或绝对）
LOG_FILE = "nomoregrind.log"

# 额外打印详细信息（调试）
VERBOSE = False

# ---------------------------
# Debug / time acceleration
# ---------------------------
# 开启 DEBUG 模式后，时间将按 TIME_SCALE 加速（用于快速测试）
DEBUG_MODE = False
# 时间缩放倍数（例如 360 表示 1 秒等于 6 分钟）
TIME_SCALE = 360

# 人为设置的虚拟小时（仅在 DEBUG_MODE=True 时生效）
# 值应为 0-23
FAKE_HOUR = 14

