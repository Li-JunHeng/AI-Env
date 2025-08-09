"""
工具函数模块。

提供一些通用的辅助函数，例如解析环境变量文件、字符串处理等。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict

__all__ = [
    "ENV_LINE",
    "parse_env_file",
    "sh_quote",
    "mask",
    "select_keys",
]

# 用于匹配简单的 "KEY=VALUE" 行的正则表达式
# 该表达式忽略开头可能的 "export"，并捕获键与值
ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$")


def sh_quote(val: str) -> str:
    """安全地对字符串进行单引号引用。

    在 POSIX shell 中，将值包裹在单引号中，并转义内部的单引号，防止注入问题。

    参数:
        val: 待转义的字符串。

    返回:
        转义并包裹后的字符串。
    """
    return "'" + val.replace("'", "'\\''") + "'"


def mask(val: str) -> str:
    """对敏感字符串做打码处理，只保留前四个字符。

    如果输入为空字符串，则返回 "(empty)"。

    参数:
        val: 需要打码的字符串。

    返回:
        打码后的字符串形式。
    """
    if not val:
        return "(empty)"
    head = val[:4]
    return f"{head}******** (len={len(val)})"


def parse_env_file(p: Path) -> Dict[str, str]:
    """解析 .env 文件，返回键值对字典。

    该函数忽略以 "#" 开头的注释以及空行，支持去除值两端的引号。

    参数:
        p: 要解析的文件路径。

    返回:
        包含环境变量键值对的字典。
    """
    data: Dict[str, str] = {}
    if not p.exists():
        return data
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = ENV_LINE.match(line)
        if not m:
            continue
        k, raw_v = m.group(1), m.group(2)
        v = raw_v.strip()
        # 去掉两端可能存在的单引号或双引号
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        data[k] = v
    return data


def select_keys(provider: str, kv: Dict[str, str]) -> Dict[str, str]:
    """根据 provider 过滤允许导出的环境变量。

    对 OpenAI 和 Anthropic，各自允许导出的变量不同。该函数会按 provider
    返回一个新的字典，其中只包含允许的键值对。

    参数:
        provider: 提供商类型，"openai" 或 "anthropic"。
        kv:    待过滤的环境变量字典。

    返回:
        过滤后的字典。
    """
    # 允许导出的变量白名单
    openai_keys = {"OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_ORG_ID"}
    anthropic_keys = {"ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN"}

    if provider == "openai":
        allow = openai_keys
    else:
        allow = anthropic_keys
    out = {k: v for k, v in kv.items() if k in allow}

    # Anthropic 兼容：若用户只设置了 ANTHROPIC_AUTH_TOKEN，则自动同步给 ANTHROPIC_API_KEY
    if provider == "anthropic":
        if "ANTHROPIC_API_KEY" not in out and "ANTHROPIC_AUTH_TOKEN" in out:
            out["ANTHROPIC_API_KEY"] = out["ANTHROPIC_AUTH_TOKEN"]
    return out