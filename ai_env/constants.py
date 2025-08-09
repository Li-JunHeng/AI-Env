"""
常量定义模块。

本模块集中定义了整个项目中使用的路径等常量，方便统一管理。
"""

import os
from pathlib import Path

__all__ = [
    "APP_DIR",
    "OPENAI_DIR",
    "ANTHROPIC_DIR",
    "BASE_DIR",
    "SETTINGS_FILE",
]

# 环境变量存储目录，允许通过 AI_ENV_HOME 环境变量覆盖
APP_DIR = Path(os.environ.get("AI_ENV_HOME", "~/.config/ai-env")).expanduser()

# OpenAI 与 Anthropic 配置目录
OPENAI_DIR = APP_DIR / "openai.d"
ANTHROPIC_DIR = APP_DIR / "anthropic.d"

# 当前项目的根目录（即包含 ai_env 包的目录）
BASE_DIR = Path(__file__).resolve().parent.parent

# 配置状态文件，用于记录是否已经将函数注入到终端配置文件等信息
SETTINGS_FILE = BASE_DIR / "settings.json"