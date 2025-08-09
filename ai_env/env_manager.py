"""
环境配置管理模块。

该模块负责管理不同供应商的 API 密钥配置，包括目录初始化、
创建新配置、列出配置、读取配置文件等功能。涉及的文件存储在
``~/.config/ai-env`` 下（可通过环境变量 AI_ENV_HOME 覆盖）。
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

from .constants import APP_DIR, OPENAI_DIR, ANTHROPIC_DIR
from .utils import parse_env_file, select_keys, sh_quote

__all__ = [
    "ensure_dirs",
    "envfile",
    "list_profiles",
    "load_env",
    "create_profile_template",
    "print_exports",
    "print_off",
    "ACTIVE_VARS",
]

# 当使用 ``use`` 命令激活某一配置后，会在环境中设置该变量
ACTIVE_VARS = {
    "openai": "AI_ENV_ACTIVE_OPENAI_PROFILE",
    "anthropic": "AI_ENV_ACTIVE_ANTHROPIC_PROFILE",
}


def ensure_dirs() -> None:
    """确保配置目录存在。

    如果目录不存在，则自动创建。该函数应在程序启动时调用，
    确保 ``openai.d`` 与 ``anthropic.d`` 子目录存在。
    """
    for d in (OPENAI_DIR, ANTHROPIC_DIR):
        d.mkdir(parents=True, exist_ok=True)


def envfile(provider: str, profile: str) -> Path:
    """根据提供商与配置名返回对应的 .env 文件路径。

    参数:
        provider: 提供商类型，"openai" 或 "anthropic"。
        profile:  配置名称。

    返回:
        对应配置文件的 ``Path`` 对象。
    """
    base = OPENAI_DIR if provider == "openai" else ANTHROPIC_DIR
    return base / f"{profile}.env"


def list_profiles(provider: Optional[str] = None) -> Dict[str, List[str]]:
    """列出已有的配置文件。

    如果 ``provider`` 为 None，则同时列出 OpenAI 与 Anthropic 的配置。
    否则只列出指定 provider 的配置。

    参数:
        provider: "openai"、"anthropic" 或 None。

    返回:
        字典，键为 provider，值为对应的配置名称列表。
    """
    result: Dict[str, List[str]] = {}
    if provider is None or provider == "openai":
        result["openai"] = sorted([f.stem for f in OPENAI_DIR.glob("*.env")])
    if provider is None or provider == "anthropic":
        result["anthropic"] = sorted([f.stem for f in ANTHROPIC_DIR.glob("*.env")])
    return result


def load_env(provider: str, profile: str) -> Dict[str, str]:
    """加载指定配置文件，返回环境变量字典。

    参数:
        provider: 提供商类型，"openai" 或 "anthropic"。
        profile:  配置名称。

    返回:
        经过 ``select_keys`` 过滤后的环境变量字典。
    """
    p = envfile(provider, profile)
    kv = parse_env_file(p)
    return select_keys(provider, kv)


def create_profile_template(provider: str, profile: str) -> str:
    """创建新的配置模板文件。

    若目标文件已存在则抛出异常。该函数不会直接写入磁盘，
    只是返回模板内容，调用者负责写文件和设置权限。

    参数:
        provider: 提供商类型，"openai" 或 "anthropic"。
        profile:  配置名称。

    返回:
        模板内容字符串。
    """
    target = envfile(provider, profile)
    if target.exists():
        raise FileExistsError(f"配置已存在: {target}")
    if provider == "openai":
        tpl = f"""# {target}
# OpenAI profile template
OPENAI_API_KEY="sk-xxxx"
# 多数生态支持该变量；如不需要可留空或删除
OPENAI_BASE_URL="https://api.openai.com/v1"
# 可选
# OPENAI_ORG_ID="org_xxx"
"""
    else:
        tpl = f"""# {target}
# Anthropic (Claude) profile template
# 官方环境变量：
ANTHROPIC_API_KEY="sk-ant-xxxx"
# 你的工具若使用 ANTHROPIC_AUTH_TOKEN，这里也可写；脚本会自动同步到 ANTHROPIC_API_KEY
# ANTHROPIC_AUTH_TOKEN="sk-ant-xxxx"
# 非官方但常见的 base url 变量名（也可留空）
ANTHROPIC_BASE_URL="https://api.anthropic.com"
"""
    return tpl


def print_exports(provider: str, kv: Dict[str, str], profile: str) -> None:
    """打印 export/unset 指令，以便调用者通过 eval 执行。

    先输出 unset 指令清除旧变量，再输出新的 export 指令，最后记录当前激活的配置。

    参数:
        provider: 提供商类型，"openai" 或 "anthropic"。
        kv:       要导出的环境变量字典。
        profile:  当前使用的配置名称。
    """
    # 需要清理的变量集合
    if provider == "openai":
        to_unset = sorted(list({"OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_ORG_ID"}))
    else:
        to_unset = sorted(list({"ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY"}))
    # 输出 unset
    print("unset " + " ".join(to_unset), flush=True)
    # 输出新的 export 指令
    for k, v in kv.items():
        print(f"export {k}={sh_quote(v)}", flush=True)
    # 标记当前激活的 profile
    active_var = ACTIVE_VARS[provider]
    print(f"export {active_var}={sh_quote(profile)}", flush=True)


def print_off(provider: Optional[str]) -> None:
    """打印 unset 指令以关闭配置。

    当 provider 为 None 或 "all" 时，会清除所有支持的变量；否则只清除相应 provider 的变量。

    参数:
        provider: "openai"、"anthropic"、"all" 或 None。
    """
    if provider is None or provider == "all":
        # 清除所有变量
        vars_to_unset = sorted(list({
            "OPENAI_API_KEY",
            "OPENAI_BASE_URL",
            "OPENAI_ORG_ID",
            "ANTHROPIC_API_KEY",
            "ANTHROPIC_BASE_URL",
            "ANTHROPIC_AUTH_TOKEN",
        }))
        active_vars_to_unset = " ".join([ACTIVE_VARS['openai'], ACTIVE_VARS['anthropic']])
        print("unset " + " ".join(vars_to_unset), flush=True)
        print(f"unset {active_vars_to_unset}", flush=True)
    elif provider == "openai":
        vars_to_unset = sorted(list({"OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_ORG_ID"}))
        print("unset " + " ".join(vars_to_unset), flush=True)
        print(f"unset {ACTIVE_VARS['openai']}", flush=True)
    elif provider == "anthropic":
        vars_to_unset = sorted(list({"ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN"}))
        print("unset " + " ".join(vars_to_unset), flush=True)
        # 同时清理额外复制的 ANTHROPIC_API_KEY
        print("unset ANTHROPIC_API_KEY", flush=True)
        print(f"unset {ACTIVE_VARS['anthropic']}", flush=True)
    else:
        print(f"# 未知 provider: {provider}", flush=True)