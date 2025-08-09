#!/usr/bin/env python3
"""
项目入口脚本。

该脚本作用相当于一个薄包装，委托 ``ai_env.cli.main`` 完成实际的命令行解析与处理。
用户可以通过 ``python ai_env.py`` 或将该脚本放入 PATH 并直接运行 ``ai_env`` 来使用。
"""

from ai_env.cli import main


if __name__ == "__main__":
    main()