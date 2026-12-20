---
name: claude-code-voice-input
description: 在 Windows（无 CUDA 的 AMD/Intel 机器也可）为 Claude Code CLI 配置系统级离线语音输入（Handy + SenseVoiceSmall，纯 CPU 转写后 Ctrl+V 粘贴到终端输入框）。在用户要求「装语音输入 / 配置语音输入 / 让 Claude Code 支持语音 / 语音转文字到 CLI / Handy 配置」时使用。
---

# claude-code-voice-input

给 Claude Code CLI 配一个系统级离线听写：全局快捷键说话 → 本地 CPU 转写 → 自动 Ctrl+V 粘贴到当前聚焦的输入框。

## 关键事实（先记住）

- 核心程序是开源 [cjpais/Handy](https://github.com/cjpais/Handy)（MIT）。**不要**把它当成本项目的一部分；不复制它的源码/安装包/模型。
- Handy 快捷键必须是 **修饰键 + 主键**；`空格+V` 这种两个普通键注册不上。推荐 **`alt+shift`**（纯修饰键；轻按一次开始、再按一次停止）。
- 无 NVIDIA 机器的首选配置：`transcribe_accelerator=cpu`、模型 `SenseVoiceSmall Q8_0`（241 MB，中文 ~20x 实时）。默认 `auto` 会走 Vulkan 核显，反而慢 5 倍。
- `auto_submit=false`：粘贴后不自动回车，由用户确认发送。
- 启动后等 1~1.5 s 再说话（WASAPI 麦克风流首次就绪要 0.7~1.4 s）；**不要按住说话**，用「按一下开始 / 再按一下结束」。
- 便携版数据都在 `<便携目录>/Data/`（`settings_store.json`、`models/`、`logs/handy.log`、`history.db`）。
- 目录带 Windows `Low Mandatory Level` 标签时，低完整性进程无法粘贴到普通窗口、也无法写托盘/自启。先查 `icacls`。

## 流程

1. **安装 Handy**：从 GitHub Releases 下 `Handy_<ver>_x64-setup.exe`，校验 SHA256（API `assets[].digest`），用 7-Zip 解包成便携版，并写入 `portable` 文件（内容 `Handy Portable Mode`）。或 `winget install cjpais.Handy`。
2. **运行一次 `handy.exe --list-devices`** 生成 `Data/settings_store.json`。
3. **下载模型**到 `Data/models/`：用仓库的 `scripts/download_model.py`（hf-mirror 镜像 + 并行 Range + SHA256），或在 Handy 模型页点下载。
4. **写配置**：`python -X utf8 scripts/configure_portable.py --portable-dir <dir>`（快捷键 alt+shift、cpu、模型、语言 zh、ctrl_v 粘贴、autostart、start_hidden、托盘）。
5. **启动** `handy.exe`（普通用户身份）。自启由 Handy 启动时写入 `HKCU\...\Run`。
6. **验证**：见 `docs/verification.md`（`--list-devices`、`--transcribe-file --json`、`logs/handy.log` 中 `Registered handy-keys shortcut`、`Integrity levels`、`Text pasted successfully`）。
7. **使用**：聚焦 Claude Code 输入框 → `Alt+Shift` 轻按开始 → 等 1~1.5 s → 说话 → 再按一次 → 检查粘贴文字 → 自己按 Enter。

## 排查清单

| 现象 | 检查 |
|---|---|
| 快捷键没反应 | `logs/handy.log` 是否 `Registered handy-keys shortcut: transcribe -> ...`；是否改过 `bindings.transcribe.current_binding` |
| 录音 0 样本 / 开头丢字 | 开始后太早说话；WASAPI 首次就绪 0.7~1.4 s；重按一次 |
| 粘贴被 Blocked / 托盘拒绝访问 | `icacls <exe>` 是否 Low Mandatory Level（用 `scripts/check_integrity.ps1`）；目标窗口是否管理员权限 |
| 粘贴贴到别处 | 转写完成前焦点被通知/别的窗口抢走；重新聚焦输入框再按一次 |
| 转写慢 | `transcribe_accelerator` 设为 `cpu`；换更小模型 |
| 模型下载不动 | 用 `hf-mirror.com` 镜像（HuggingFace 可能不可达） |
