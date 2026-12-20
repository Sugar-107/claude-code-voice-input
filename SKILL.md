---
name: claude-code-voice-input
description: 在 Windows（无 CUDA 的 AMD/Intel 机器也可）为 Claude Code CLI 配置系统级离线语音输入（Handy + Qwen3-ASR-0.6B / SenseVoiceSmall，always-on 麦克风即按即录、纯 CPU 转写后 Ctrl+V 粘贴到终端输入框）。在用户要求「装语音输入 / 配置语音输入 / 让 Claude Code 支持语音 / 语音转文字到 CLI / 换更好的语音模型 / Handy 配置 / 按键漏语音」时使用。
---

# claude-code-voice-input

给 Claude Code CLI 配一个系统级离线听写：全局快捷键说话 → 本地 CPU 转写 → 自动 Ctrl+V 粘贴到当前聚焦的输入框。

## 关键事实（先记住）

- 核心程序是开源 [cjpais/Handy](https://github.com/cjpais/Handy)（MIT）。**不要**把它当成本项目的一部分；不复制它的源码/安装包/模型。
- Handy 快捷键必须是 **修饰键 + 主键**；`空格+V` 这种两个普通键注册不上。推荐 **`alt+shift`**（纯修饰键；轻按一次开始、再按一次停止）。
- 无 NVIDIA 机器的首选配置：`transcribe_accelerator=cpu`；**默认模型 `Qwen3-ASR-0.6B Q8_0`**（850 MB，中英混合最准，CPU ~5-8x 实时）。轻量备选 `SenseVoiceSmall Q8_0`（241 MB，20x 实时但 GitHub→get up）。默认 `auto` 会走 Vulkan 核显，反而慢 5 倍。
- **中文真流式（边录边出字）目前不推荐**：`nemotron-3.5-asr-streaming-0.6b`（18.9% 中文错误率，GitHub→GTAP）、`Voxtral-Mini-4B-Realtime`（CPU 0.6~1.2x，比实时还慢）。Handy 的 streaming 只对 `supports_streaming=true` 模型生效（`Live streaming transcription started` + 400×120 live overlay）。
- **按键漏语音的解法**：`always_on_microphone=true` + `lazy_stream_close=true`（启动即常开麦克风流，按下到 recording ready 约 3.6 ms）+ `extra_recording_buffer_ms=400` + `model_unload_timeout=never`。
- `auto_submit=false`：粘贴后不自动回车，由用户确认发送。
- `custom_words`（GitHub, Claude Code, readme, skill, CLI）对 Qwen3-ASR 有正向帮助。
- 便携版数据都在 `<便携目录>/Data/`（`settings_store.json`、`models/`、`logs/handy.log`、`history.db`）。
- 目录带 Windows `Low Mandatory Level` 标签时，低完整性进程无法粘贴到普通窗口、也无法写托盘/自启。先查 `icacls`。

## 流程

1. **安装 Handy**：从 GitHub Releases 下 `Handy_<ver>_x64-setup.exe`，校验 SHA256（API `assets[].digest`），用 7-Zip 解包成便携版，并写入 `portable` 文件（内容 `Handy Portable Mode`）。或 `winget install cjpais.Handy`。
2. **运行一次 `handy.exe --list-devices`** 生成 `Data/settings_store.json`。
3. **下载模型**到 `Data/models/`：用仓库的 `scripts/download_model.py`（hf-mirror 镜像 + 并行 Range + SHA256；偶发 HEAD 502 已自动 Range 兜底），或在 Handy 模型页点下载。
4. **写配置**：`python -X utf8 scripts/configure_portable.py --portable-dir <dir>`（alt+shift、cpu、Qwen3-ASR-0.6B、custom_words、always_on_microphone、lazy_stream_close、extra buffer 400、unload never、autostart、start_hidden、托盘）。
5. **启动** `handy.exe`（普通用户身份）。自启由 Handy 启动时写入 `HKCU\...\Run`。
6. **验证**：见 `docs/verification.md`（`--list-devices`、`--transcribe-file --json`、`logs/handy.log` 中 `Registered handy-keys shortcut`、`Integrity levels`、`Text pasted successfully`、`Microphone mode - always_on: true`、`start completed in ~4ms`）。
7. **使用**：聚焦 Claude Code 输入框 → `Alt+Shift` 轻按开始（无需等待，直接说）→ 说完再按一次 → 检查粘贴文字 → 自己按 Enter。

## 排查清单

| 现象 | 检查 |
|---|---|
| 快捷键没反应 | `logs/handy.log` 是否 `Registered handy-keys shortcut: transcribe -> ...`；是否改过 `bindings.transcribe.current_binding` |
| 录音 0 样本 / 开头丢字 | 是否开了 `always_on_microphone`；`extra_recording_buffer_ms` 是否 ≥ 300；仍为 0 时看 `VAD at stop` 日志；重按一次 |
| 粘贴被 Blocked / 托盘拒绝访问 | `icacls <exe>` 是否 Low Mandatory Level（用 `scripts/check_integrity.ps1`）；目标窗口是否管理员权限 |
| 粘贴贴到别处 | 转写完成前焦点被通知/别的窗口抢走；重新聚焦输入框再按一次 |
| 转写慢 | `transcribe_accelerator` 设为 `cpu`；换 Qwen3-ASR-0.6B（~5x）或 SenseVoiceSmall（~20x，准确度换速度） |
| GitHub 被写成 get up | 换 Qwen3-ASR-0.6B（或 1.7B），并加 `custom_words` |
| 模型下载不动 | 用 `hf-mirror.com` 镜像（HuggingFace 可能不可达）；`download_model.py` 会 Range 兜底 |
| 想看实时字幕 | 只有 streaming 模型能显示（nemotron/voxtral），中文准确度差；不建议 |
