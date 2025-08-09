"""
配置功能模块。

该模块负责扫描终端配置文件（如 ``~/.zshrc``、``~/.bashrc`` 等），
并自动插入 ``ai-env`` 命令的定义，使用户可以直接在 shell 中调用
``ai-env`` 命令来切换环境。

插入操作会记录在项目根目录的 ``settings.json`` 中，避免重复插入。
"""

from __future__ import annotations

import json
import os
import platform
from pathlib import Path
from typing import List, Optional, Dict, Any

from .constants import SETTINGS_FILE

__all__ = [
    "load_settings",
    "save_settings",
    "get_shell_config_candidates",
    "install_shell_config",
]


def load_settings() -> Dict[str, Any]:
    """加载 settings.json 配置。

    如果文件不存在则返回空字典。该文件用于记录终端配置是否已经插入过。

    返回:
        配置字典。
    """
    if SETTINGS_FILE.exists():
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception:
            # 如果文件损坏，则忽略并返回空字典
            return {}
    return {}


def save_settings(settings: Dict[str, Any]) -> None:
    """保存 settings.json 配置。

    参数:
        settings: 需要保存的配置字典。
    """
    try:
        SETTINGS_FILE.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        # 失败时忽略，但不应影响主流程
        pass


def get_shell_config_candidates() -> List[Path]:
    """获取可能的终端配置文件列表。

    根据不同操作系统以及用户默认的 shell，返回一系列可能的 shell 配置文件路径，供后续扫描。
    优先顺序按照当前环境变量 ``SHELL`` 指定的默认 shell 来排列。例如，在 macOS
    默认使用 zsh 时，会优先尝试 ``~/.zshrc``；若该文件不存在则退回其他候选文件。

    返回:
        可能存在的配置文件路径列表，按优先级排序。
    """
    home = Path.home()
    system = platform.system().lower()
    candidates: List[Path] = []
    # 获取当前 SHELL 环境变量来判断优先级
    shell_env = os.environ.get("SHELL", "").lower()

    def append_if_not_exists(lst: List[Path], p: Path) -> None:
        """辅助函数，避免重复追加候选路径。"""
        if p not in lst:
            lst.append(p)

    if system in ("linux", "darwin"):  # POSIX 系统
        # 根据默认 shell 优先安排候选文件
        if "zsh" in shell_env:
            append_if_not_exists(candidates, home / ".zshrc")
            append_if_not_exists(candidates, home / ".zprofile")
            append_if_not_exists(candidates, home / ".zlogin")
        elif "bash" in shell_env:
            append_if_not_exists(candidates, home / ".bashrc")
            append_if_not_exists(candidates, home / ".bash_profile")
        elif "fish" in shell_env:
            # fish shell 使用 config.fish
            append_if_not_exists(candidates, home / ".config" / "fish" / "config.fish")
        # 附加一组通用候选
        append_if_not_exists(candidates, home / ".zshrc")
        append_if_not_exists(candidates, home / ".bashrc")
        append_if_not_exists(candidates, home / ".bash_profile")
        append_if_not_exists(candidates, home / ".profile")
    elif system == "windows":
        # Windows 默认使用 PowerShell；尝试用户文档目录下的 profile
        documents = Path(os.path.expanduser("~/Documents"))
        ps_profile = documents / "PowerShell" / "Microsoft.PowerShell_profile.ps1"
        append_if_not_exists(candidates, ps_profile)
        # 尝试 Git Bash 配置
        append_if_not_exists(candidates, home / ".bashrc")
        append_if_not_exists(candidates, home / ".bash_profile")
    else:
        # 未知系统，尝试通用配置
        append_if_not_exists(candidates, home / ".zshrc")
        append_if_not_exists(candidates, home / ".bashrc")
        append_if_not_exists(candidates, home / ".bash_profile")
        append_if_not_exists(candidates, home / ".profile")
    return candidates


def install_shell_config(script_path: Optional[Path] = None) -> Optional[Path]:
    """在终端配置文件中安装 ``ai-env`` 命令。

    该函数会读取 ``settings.json``，若已标记为已安装则不再重复安装。
    如果 ``script_path`` 未提供，则自动推断当前脚本所在路径（即项目根目录下的 ``ai_env.py``）。
    安装完成后将修改的文件路径记录在 settings.json 中。

    参数:
        script_path: ``ai_env.py`` 的绝对路径，可省略；省略时自动推断。

    返回:
        如果成功插入配置，返回修改的配置文件路径；否则返回 None。
    """
    settings = load_settings()
    if settings.get("shell_config_inserted"):
        # 已经插入过，直接返回记录的路径
        path_str = settings.get("shell_config_path")
        return Path(path_str) if path_str else None

    # 自动推断 script_path
    if script_path is None:
        # __file__ 位于 ai_env/config_manager.py；上级目录是 ai_env 包，再上级是项目根目录
        script_path = Path(__file__).resolve().parent.parent / "ai_env.py"

    # 准备插入的标记和内容
    system = platform.system().lower()
    # 统一使用换行符 "\n" 以避免不同平台差异
    marker_begin = "# ai-env 自动生成配置: 开始"
    marker_end = "# ai-env 自动生成配置: 结束"

    if system == "windows":
        # PowerShell 风格
        insert_lines = [
            marker_begin,
            f"function ai-env {{",
            f"    $output = python \"{script_path}\" @args",
            # 简单判断输出是否以 unset 或 export 开头，以决定是否评估或打印
            f"    if ($output -match '^(unset|export)') {{",
            f"        Invoke-Expression $output",
            f"    }} else {{",
            f"        Write-Host $output",
            f"    }}",
            f"}}",
            marker_end,
            "",
        ]
    else:
        # POSIX 风格：使用 case 语句判断输出前缀，避免将普通文本送入 eval
        insert_lines = [
            marker_begin,
            f"ai-env() {{",
            f"    local output",
            f"    output=$(python \"{script_path}\" \"$@\")",
            f"    case \"$output\" in",
            f"      unset*|export*) eval \"$output\" ;;",
            f"      *) printf '%s\n' \"$output\" ;;",
            f"    esac",
            f"}}",
            marker_end,
            "",
        ]

    # 查找第一个存在的配置文件并尝试插入
    for cfg in get_shell_config_candidates():
        try:
            cfg_path = cfg.expanduser()
            if not cfg_path.exists():
                # 如果文件不存在，则跳过
                continue
            content = cfg_path.read_text(encoding="utf-8", errors="ignore")
            # 如果已包含 ai-env 标记，则认为已安装，不再重复
            if marker_begin in content or "ai-env()" in content or "function ai-env" in content:
                settings["shell_config_inserted"] = True
                settings["shell_config_path"] = str(cfg_path)
                save_settings(settings)
                return cfg_path
            # 否则在文件末尾附加定义
            with cfg_path.open("a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(insert_lines))
            settings["shell_config_inserted"] = True
            settings["shell_config_path"] = str(cfg_path)
            save_settings(settings)
            return cfg_path
        except Exception:
            # 失败时继续尝试下一个文件
            continue
    # 如果循环结束仍未插入，则标记尝试失败
    return None