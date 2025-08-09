"""
命令行接口模块。

此模块负责解析命令行参数，并调用相应的业务逻辑。运行 ``python ai_env.py`` 即会
调用本模块的 ``main`` 函数。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from .env_manager import (
    ensure_dirs,
    list_profiles,
    load_env,
    create_profile_template,
    envfile,
    print_exports,
    print_off,
    ACTIVE_VARS,
)
from .config_manager import install_shell_config
from .constants import APP_DIR
from .utils import mask


def cmd_use(args: argparse.Namespace) -> None:
    provider = args.provider
    profile = args.profile
    p = envfile(provider, profile)
    if not p.exists():
        print(f"# profile not found: {p}", file=sys.stderr)
        sys.exit(1)
    kv = load_env(provider, profile)
    print_exports(provider, kv, profile)


def cmd_off(args: argparse.Namespace) -> None:
    print_off(args.provider)


def cmd_list(args: argparse.Namespace) -> None:
    provider = args.provider
    profiles = list_profiles(provider)
    if provider:
        # 指定了 provider，打印单个部分
        base = "openai" if provider == "openai" else "anthropic"
        base_dir = APP_DIR / ("openai.d" if provider == "openai" else "anthropic.d")
        print(f"# profiles in {base_dir}:")
        for name in profiles.get(base, []):
            print(name)
    else:
        # 两个都打印
        oa_dir = APP_DIR / "openai.d"
        at_dir = APP_DIR / "anthropic.d"
        print(f"# openai profiles in {oa_dir}:")
        for name in profiles.get("openai", []):
            print(name)
        print(f"# anthropic profiles in {at_dir}:")
        for name in profiles.get("anthropic", []):
            print(name)


def cmd_new(args: argparse.Namespace) -> None:
    provider = args.provider
    profile = args.profile
    try:
        tpl = create_profile_template(provider, profile)
    except FileExistsError as e:
        print(f"# {e}", file=sys.stderr)
        sys.exit(1)
    target = envfile(provider, profile)
    # 写入文件并设置权限
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(tpl, encoding="utf-8")
    # 设置 600 权限
    try:
        os.chmod(target, 0o600)
    except PermissionError:
        # Windows 下可能不支持 chmod，忽略
        pass
    print(f"# created {target}")


def cmd_edit(args: argparse.Namespace) -> None:
    provider = args.provider
    profile = args.profile
    target = envfile(provider, profile)
    if not target.exists():
        print(f"# profile not found: {target}", file=sys.stderr)
        sys.exit(1)
    print(f"# 配置文件路径: {target}")
    try:
        import pyperclip
        pyperclip.copy(str(target))
        print("# 路径已复制到剪切板")
    except Exception as e:
        print(f"# 复制到剪切板失败: {e}")


def cmd_show(_: argparse.Namespace) -> None:
    # 展示当前激活的 profile
    print("# current active profiles (from environment):")
    for prov in ("openai", "anthropic"):
        v = os.environ.get(ACTIVE_VARS[prov], "(none)")
        print(f"#   {prov}: {v}")
    # 展示环境变量（打码）
    print("# current variables (masked):")
    oa_key = os.environ.get("OPENAI_API_KEY", "")
    print(f"#   OPENAI_API_KEY = {mask(oa_key)}")
    print(f"#   OPENAI_BASE_URL = {os.environ.get('OPENAI_BASE_URL', '(empty)')}")
    org = os.environ.get("OPENAI_ORG_ID")
    if org:
        print(f"#   OPENAI_ORG_ID = {org}")
    an_key = os.environ.get("ANTHROPIC_API_KEY", "") or os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
    print(f"#   ANTHROPIC_API_KEY = {mask(an_key)}")
    ab = os.environ.get("ANTHROPIC_BASE_URL", "(empty)")
    print(f"#   ANTHROPIC_BASE_URL = {ab}")


def cmd_path(_: argparse.Namespace) -> None:
    print(str(APP_DIR))


def cmd_config(args: argparse.Namespace) -> None:
    # 安装终端配置
    modified = install_shell_config()
    if modified:
        print(f"# 已更新终端配置文件: {modified}")
        print("# 请重新加载终端配置或重新打开终端使之生效。")
    else:
        print("# 未找到可更新的终端配置文件或已经配置过，跳过安装。")


def build_parser() -> argparse.ArgumentParser:
    # 使用 RawTextHelpFormatter 保留换行，方便显示多行中文说明
    parser = argparse.ArgumentParser(
        prog="ai-env",
        # 使用尖括号容易被 shell 解释器认为是重定向，故这里不使用 <> 符号
        usage="ai-env 命令 [选项]",
        description=(
            "ai-env 是用于在当前 shell 中快速切换 AI API 配置的工具。\n"
            "每个命令都有对应的子命令和参数，可使用 '-h' 查看详情。"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    # 子命令解析器不要求必须指定命令，如果用户未提供命令，则在 main 中打印帮助
    subparsers = parser.add_subparsers(dest="cmd")

    # use
    p_use = subparsers.add_parser("use", help="根据指定配置导出环境变量 use <provider> <profile>")
    p_use.add_argument("provider", choices=["openai", "anthropic"], help="选择 provider")
    p_use.add_argument("profile", help="配置名称")
    p_use.set_defaults(func=cmd_use)

    # off
    p_off = subparsers.add_parser("off", help="清理已导出的环境变量 off [provider|all]")
    p_off.add_argument("provider", nargs="?", choices=["openai", "anthropic", "all"], help="关闭指定 provider 或全部")
    p_off.set_defaults(func=cmd_off)

    # list
    p_list = subparsers.add_parser("list", help="列出已有配置文件 list [provider]")
    p_list.add_argument("provider", nargs="?", choices=["openai", "anthropic"], help="列出指定 provider 的配置")
    p_list.set_defaults(func=cmd_list)

    # new
    p_new = subparsers.add_parser("new", help="创建新配置模板文件 new <provider> <profile>")
    p_new.add_argument("provider", choices=["openai", "anthropic"], help="选择 provider")
    p_new.add_argument("profile", help="配置名称")
    p_new.set_defaults(func=cmd_new)

    # edit
    p_edit = subparsers.add_parser("edit", help="编辑指定配置文件 edit <provider> <profile>")
    p_edit.add_argument("provider", choices=["openai", "anthropic"], help="选择 provider")
    p_edit.add_argument("profile", help="配置名称")
    p_edit.set_defaults(func=cmd_edit)

    # show
    p_show = subparsers.add_parser("show", help="显示当前激活配置 show")
    p_show.set_defaults(func=cmd_show)

    # path
    p_path = subparsers.add_parser("path", help="打印配置存储目录 path")
    p_path.set_defaults(func=cmd_path)

    # config
    p_config = subparsers.add_parser("config", help="安装 ai-env 函数到终端配置文件 config")
    p_config.set_defaults(func=cmd_config)

    return parser


def main(argv: Optional[List[str]] = None) -> None:
    ensure_dirs()
    parser = build_parser()
    args = parser.parse_args(argv)
    # 调用相应的命令处理函数
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()