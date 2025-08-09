# ai-env 项目说明

`ai-env` 是一个简单实用的命令行工具，用于在终端环境中快速切换不同 AI 提供商的 API
配置。通过 `eval` 执行该工具输出的 `export/unset` 指令，可以立即在当前 shell
中设置或清理相关环境变量，无需手动编辑配置文件。

## 安装使用

1. 将整个项目复制到合适的位置，例如 `~/Tools/ai-env/`。
2. 请确保您的终端配置文件（如 `.zshrc`, `.bashrc` 等）路径已正确填写到项目根目录下的 `settings.json` 文件中。这一步是为了让 `ai-env` 工具能够自动识别并修改正确的配置文件。如果您不确定配置文件的位置，请参考以下指南：
   - 对于大多数Linux和macOS系统，默认的shell配置文件可能位于 `~/.zshrc` 或 `~/.bashrc`。
   - Windows用户如果使用PowerShell，则相关设置可能存在于 `~/Documents/PowerShell/Microsoft.PowerShell_profile.ps1`。
3. 运行一次安装命令，将 `ai-env` 函数插入到您的终端配置文件中：

   ```bash
   python ai_env.py config
   ```

   执行成功后会提示修改了哪个配置文件，请重新打开终端或执行 `source` 命令
   以加载新的配置。

3. 在终端中即可使用 `ai-env` 函数。例如：

   ```bash
   # 列出所有配置
   ai-env list

   # 创建一个名为 default 的 OpenAI 配置
   ai-env new openai default

   # 编辑该配置文件（会显示路径并自动复制到剪切板）
   ai-env edit openai default

   # 使用该配置
   ai-env use openai default

   # 查看当前已激活的配置及遮罩后的变量
   ai-env show

   # 清理所有环境变量
   ai-env off all
   ```

## 命令概述

| 命令                          | 说明                                                        |
|-----------------------------|-------------------------------------------------------------|
| `use <provider> <profile>`  | 根据指定配置输出 `export` 指令，provider 为 `openai` 或 `anthropic` |
| `off [provider/all]`        | 输出 `unset` 指令，清理变量                                   |
| `list [provider]`           | 列出已有的配置文件                                          |
| `new <provider> <profile>`  | 创建新的配置模板文件                                        |
| `edit <provider> <profile>` | 使用 `$EDITOR` 编辑配置文件                                 |
| `show`                      | 显示当前激活的配置及遮罩后的变量                            |
| `path`                      | 打印配置目录（默认为 `~/.config/ai-env`）                  |
| `config`                    | 自动将 `ai-env` 函数安装到 shell 配置文件                  |

## 配置文件管理

配置文件默认存放在 `~/.config/ai-env/openai.d/` 与 `~/.config/ai-env/anthropic.d/` 下，可通过设置
环境变量 `AI_ENV_HOME` 自定义根目录。文件扩展名为 `.env`，内容为常见的
`KEY=VALUE` 格式。每个配置文件只读取允许的变量，其余内容会被忽略。

## 支持的环境变量

每个提供商支持的环境变量如下：

| Provider | 环境变量 | 说明 |
|----------|----------|------|
| OpenAI | OPENAI_API_KEY | API密钥 |
| OpenAI | OPENAI_BASE_URL | API基础URL（可选） |
| OpenAI | OPENAI_ORG_ID | 组织ID（可选） |
| Anthropic | ANTHROPIC_API_KEY | API密钥 |
| Anthropic | ANTHROPIC_AUTH_TOKEN | 认证令牌（会自动同步到API_KEY） |
| Anthropic | ANTHROPIC_BASE_URL | API基础URL（可选） |

## 跨平台说明

本工具对常见的 POSIX 系统（Linux、macOS）以及 Windows 做了一定的兼容性处理：

- 在 POSIX 系统中，会在 `.zshrc`、`.bashrc`、`.bash_profile`、`.profile` 等文件中查找并插入
  `ai-env` 函数定义。
- 在 Windows 中，优先在 `~/Documents/PowerShell/Microsoft.PowerShell_profile.ps1`
  中插入 PowerShell 版本的 `ai-env` 函数。如果存在 Git Bash 的配置文件也会尝试。

如果找不到任何可插入的配置文件，`config` 命令不会执行任何操作并给出提示。

## 注意事项

- `ai-env` 会修改终端配置文件，请在执行 `config` 命令前确保你对该文件有备份或理解其作用。
- 项目根目录的 `settings.json` 用于记录是否已经向终端配置文件插入过函数定义，请勿随意删除。如果删除，将会重新尝试插入。
- 若在 Windows 使用 PowerShell，请确保系统中已安装 Python，并已添加至 PATH。
- 配置文件创建后会被设置为仅用户可读权限（0x600），以保护敏感信息。
