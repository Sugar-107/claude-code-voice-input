# claude-code-voice-input

![语音输入演示：在 Claude Code CLI 里按 Alt+Shift 说话，转写文本自动粘贴进输入框](assets/voice-input-demo.gif)

在 **Windows / macOS / Linux** 上，给 **Claude Code CLI** 加上系统级离线语音输入的一套可复用方法——**不只是一份 Windows 无 CUDA 配置**：从电脑环境检测（CUDA / Apple Silicon / 核显 / CPU）、候选模型自动测速与选型（高性能机器优先测 streaming 实时字幕模型，普通机器选 CPU 最优模型）、Handy 安装、快捷键与开机自启配置，到验证到可用为止的完整流程，都可以按 §0 的提示词交给 Claude Code 自动执行；本仓库同时包含**候选工具对比、真实录音实测结果、踩坑记录、可复用脚本与模型测评报告**。

> 全局快捷键说话 → 本地模型离线转写 → 自动 Ctrl+V 粘贴进当前聚焦的输入框（Claude Code CLI 终端提示框）→ 你确认后按回车发送。

不绑定账号、不联网转写、不需要任何 API Key。核心程序是开源项目 [cjpais/Handy](https://github.com/cjpais/Handy)（MIT），本仓库只沉淀**选型依据、配置方法、实测踩坑和几个验证/配置小脚本**，**不搬运** Handy 的源码或安装包。

---

## 0. 给 Claude Code 的完整提示词（复制即用）

把下面整段复制到 Claude Code 里（新会话即可），它会**自动检查电脑环境 → 下载安装 Handy → 自动测速挑最佳模型 → 配好 `Alt+Shift` + 开机自启 → 自检到可用为止**：

```text
你是一个自动化 agent，请帮我在这台电脑上配置「Claude Code CLI 的离线语音输入」。
参考项目：https://github.com/Sugar-107/claude-code-voice-input
（先 fetch 该仓库的 README.md、SKILL.md、docs/verification.md、docs/model-evaluation.md，按其中流程和踩坑记录执行。）

目标（按顺序执行，直到全部满足并自检通过才算完成）：
1. 检查电脑环境：OS（Windows / macOS / Linux）、是否 Windows 11、CPU 型号与核数、内存、磁盘剩余空间、GPU（nvidia-smi 是否存在 / CUDA 版本 / 显存；AMD 核显或 Apple Silicon 也要识别）。
2. 判断算力档位：
   - 有 NVIDIA GPU + CUDA、或 Apple Silicon（Metal）、或显存 >= 8GB 的独显 → 高性能档：优先测试并选用 streaming 模型（Handy 中 supports_streaming=true 且支持中文的，如 Voxtral-Mini-4B-Realtime、nemotron-3.5-asr-streaming-0.6b），确认实时字幕可用且速度 >= 1x 实时、中文准确度可接受。
   - 只有 CPU / 核显 → 高性能档不成立：优先选中文准确且 CPU 速度 >= 3x 实时的模型（默认 Qwen3-ASR-0.6B Q8_0；追求更准可测 Qwen3-ASR-1.7B Q4_K_M；不要选 whisper-large / whisper-medium / Breeze，CPU 上太慢）。
   - 若高性能档的 streaming 模型实测中文错误明显（如把 GitHub 写成 GTAP、流式输出变英文）或速度 < 1x 实时，则回退到非流式最优模型，并在报告中说明原因。
3. 安装 Handy：从 GitHub Releases 下载 x64 安装包并校验 SHA256（API assets[].digest）；优先便携版（7-Zip 解包 + 内容为 "Handy Portable Mode" 的 portable 文件），或 winget install cjpais.Handy。
   - 关键坑：不要放在带 Windows「Low Mandatory Level」完整性标签的目录（用仓库 scripts/check_integrity.ps1 检查，icacls 可见）；如命中则复制到 D:\voice-input\ 或 %LOCALAPPDATA%\Handy\ 再启动。
4. 下载候选模型到 <Handy>/Data/models/ 并做 SHA256 校验（huggingface.co 不可达时用 hf-mirror.com；仓库 scripts/download_model.py 支持 16 线程 Range + 校验，HEAD 502 会自动兜底）。
5. 用真实测试音频自动对比模型：用 Windows SAPI（scripts/gen_test_wav.ps1）或 TTS 生成 16kHz mono 16-bit 中文+中英混合 WAV，运行
   handy.exe --transcribe-file <wav> --model <id> --json --repeat 2
   记录 best_ms / rtf / bound_backend（CPU 或 Vulkan）与 text 质量，选出最佳模型（中文 + 英文专有名词如 GitHub、Cloud Code、streaming、skill 都要对；CPU 机器上 Qwen3-ASR-0.6B 通常是均衡最优）。
   - 若 transcribe_accelerator 默认 auto：实测 CPU 与 Vulkan 核显谁快（核显常常更慢，选快的那个；一般设 cpu）。
6. 写配置（可用仓库 scripts/configure_portable.py 或在 Handy 设置里改）：
   - bindings.transcribe.current_binding = alt+shift（Handy 不支持「空格+V」这类两个普通键；macOS 上对应 option+shift）
   - bindings.cancel.current_binding = escape
   - paste_method = ctrl_v，auto_submit = false（粘贴后不自动回车，由我确认后按 Enter）
   - selected_language = zh，chinese_script = simplified
   - custom_words = GitHub, Claude Code, readme, skill, CLI（帮中英混合纠偏）
   - always_on_microphone = true，lazy_stream_close = true（常驻麦克风，按完键立刻能说）
   - extra_recording_buffer_ms = 400，model_unload_timeout = never
   - overlay_style = live
   - autostart_enabled = true，start_hidden = true，show_tray_icon = true（开机自启并隐藏到托盘）
7. 启动 Handy（普通用户身份，不要管理员），并验证直到可用：
   - 日志 Data/logs/handy.log 出现 Registered handy-keys shortcut: transcribe -> ... key: None（alt+shift）
   - Integrity levels: foreground Level(8192), Handy Some(8192)（不 Blocked）
   - Microphone mode - always_on: true，按下快捷键后 TranscribeAction::start completed 在几毫秒内
   - 用模拟按键或 --toggle-transcription 走一遍「录音 → 转写 → 粘贴」，日志出现 Text pasted successfully，且注册表 HKCU\Software\Microsoft\Windows\CurrentVersion\Run 有 Handy 项
   - 任何一项失败就修复后重测，直到全部通过；最后汇报：环境档位、选定模型与耗时、配置项、验证证据（日志原文）与遗留风险。
注意：不要动我当前项目里的任何文件；不要上传我的个人路径/密钥；所有模型/脚本放到 Handy 自己的目录。直接开始执行，不要等我确认；遇到不可逆操作（卸载、删除已有安装或覆盖已有配置）再先问我。
```

> 上面这段提示词已把**方法论、模型选型、核心踩坑、验收标准**都写进去了；agent 执行时可以直接用本仓库的 `scripts/` 脚本。模型实测结论见 [docs/model-evaluation.md](docs/model-evaluation.md)。

---

## 1. 为什么需要它

Claude Code 自带的 `/voice` 只认 claude.ai 账号，走第三方网关时不可用（提示 voice mode needs a claude.ai account）。

Handy 不依赖 Claude Code 的账号体系——它是**系统级听写工具**：

1. 全局快捷键录音（支持按住说话或按一下切换）
2. 本地模型离线转写（中文可用 SenseVoice / Whisper / Qwen3-ASR，全部纯 CPU 可跑）
3. 把转写结果通过剪贴板 `Ctrl+V` 粘贴到当前聚焦的输入框——也就是你终端里的 Claude Code 提示框
4. 默认**不**自动回车（`auto_submit=false`），由你确认内容后自己按 Enter 发送

## 2. 候选工具对比（2026-12 调研）

| 项目 | Star | 结论 |
|---|---|---|
| [jamiepine/voicebox](https://github.com/jamiepine/voicebox) | ~63k | 偏语音克隆/TTS 工作室；README Roadmap 里 Windows/Linux 自动粘贴（SendInput）仍未实现；Windows 安装包 CUDA 重依赖。**不适合** |
| **[cjpais/Handy](https://github.com/cjpais/Handy)** | ~43k | **推荐**：跨平台（Windows/macOS/Linux）、完全离线、按快捷键说话后自动粘贴到任意输入框、官方 x64 安装包不带 CUDA 库、有 `--transcribe-file` 无头测试入口 |
| whisper.cpp | ~56k | 底层推理库，没有现成听写 UI |
| hex / FluidVoice | 11k / 13.7k | 不适合 Windows 终端场景 |

Handy 的快捷键实现来自同作者的 crate [`handy-keys`](https://crates.io/crates/handy-keys)（也是 Handy 默认的 `keyboard_implementation`）。

## 3. 实测环境与结果

测试机：Windows 11（x64）、AMD Ryzen 7 250（8C/16T）、AMD Radeon 780M 核显、31 GB RAM、**无 NVIDIA 显卡 / 无 `nvidia-smi`**。

| 验证项 | 结果 |
|---|---|
| 是否有 CUDA 依赖 | 安装包解包后只有 `ggml-cpu-*.dll`（10 个 CPU ISA 变体）+ `ggml-vulkan.dll` + `transcribe.dll`，**没有任何 cuda/cudnn/cublas 库** |
| 默认模型（v2，推荐） | `Qwen3-ASR-0.6B-Q8_0.gguf`（850 MB，中英混合均衡最优：GitHub / readme / skill / 全双工 都能写对），CPU ~5x 实时 |
| 轻量模型 | `SenseVoiceSmall-Q8_0.gguf`（241 MB，CPU ~20x 实时；会把 GitHub 写成 get hub / get up，需配合 `custom_words`） |
| 最准模型（慢 2~3x） | `Qwen3-ASR-1.7B-Q4_K_M.gguf`（1.3 GB，~2.5-3.5x 实时；`Cloud Code` 大小写也写对）；详见 [docs/model-evaluation.md](docs/model-evaluation.md) |
| 转写速度（CPU 后端） | Qwen3-ASR-0.6B：17.5 s 音频 → 2.06 s（~8.5x）；30 s → 7.3 s（~4.2x）；8.4 s → 1.15 s（~7.3x）。SenseVoiceSmall：8.4 s → 0.41 s（~20x） |
| 默认 `auto`（Vulkan 核显） | 同一段 8.4 s 音频要 2.1 s（~4x）——**核显反而更慢**，建议强制 `cpu` |
| 中文准确度 | TTS 测试句「你好，这是一段中文语音输入测试，请帮我把刚才说的内容整理成一段话。」**逐字一致** |
| 全局快捷键 | `alt+shift` 注册成功：`Registered handy-keys shortcut: transcribe -> Hotkey { modifiers: Modifiers(SHIFT_LEFT \| OPT_LEFT \| SHIFT_RIGHT \| OPT_RIGHT), key: None }` |
| 粘贴链路 | 扬声器播放语音 → 机身麦克风拾音 → Handy 录音 → CPU 转写 → Ctrl+V；日志 `Text pasted successfully in 228ms`，新开的中文控制台窗口逐字符回读到了粘贴的中文 |
| 开机自启 + 隐藏托盘 | `autostart_enabled=true` 后 Handy 自己写入 `HKCU\...\Run`；`start_hidden=true` 后主窗口 `visible=False`，仅托盘驻留 |
| 按键即录（always-on 麦克风） | `always_on_microphone=true` + `lazy_stream_close=true`：常驻麦克风流；按 `Alt+Shift` 后 `Recording request accepted in 50µs`，`TranscribeAction::start completed in 3.6ms`，`Microphone is receiving samples; recording is ready`（对比按需开麦的 0.7~1.4 s）；`extra_recording_buffer_ms=400` 补录松键后尾音 |
| 真流式（边录边出字） | Handy 0.10.3 对 `supports_streaming=true` 的模型走 `Live streaming transcription started` + 400×120 实时字幕窗（`overlay_style=live`）；实测流式模型 `nemotron-3.5-asr-streaming-0.6b` 中文错误率 18.9%（把 GitHub 写成 GTAP），`Voxtral-Mini-4B-Realtime` CPU 上仅 0.6~1.2x 实时（跟不上）→ **中文场景不推荐流式模型**，用 Qwen3 + always-on |

复现步骤见 [docs/verification.md](docs/verification.md)；**完整模型测评与对比（8 个模型 × 真实中英混合录音的逐字结果、耗时、SHA256）见 [docs/model-evaluation.md](docs/model-evaluation.md)**。

## 4. 安装与配置

### 4.1 安装 Handy（二选一）

**A. 便携版（推荐，已验证；不写 Program Files，卸载就是删目录）**

1. 从 [Handy Releases](https://github.com/cjpais/Handy/releases) 下载 `Handy_<版本>_x64-setup.exe`（如 `Handy_0.10.3_x64-setup.exe`，约 17 MB）。
   校验：发布页 API 的 digest 即官方 SHA256，例如
   ```
   https://api.github.com/repos/cjpais/Handy/releases/latest   → assets[].digest
   certutil -hashfile Handy_0.10.3_x64-setup.exe SHA256
   ```
2. 用 7-Zip 解包到任意普通目录（**不要放在带 Low 完整性标签的目录**，见 §5.4）：
   ```powershell
   & "C:\Program Files\7-Zip\7z.exe" x -o"D:\voice-input\handy-portable" Handy_0.10.3_x64-setup.exe
   ```
3. 在解包目录里新建一个内容为 `Handy Portable Mode` 的文本文件 `portable`（无扩展名）。
   之后 Handy 的所有数据（设置、模型、录音、日志）都会存到 `Data/`，不写 `%APPDATA%`：
   ```
   D:\voice-input\handy-portable\
     handy.exe
     portable              ← 内容: Handy Portable Mode
     Data\                 ← 首次运行自动创建
       settings_store.json
       models\
       logs\handy.log
       history.db
   ```
4. 在目录里运行一次 `.\handy.exe --list-devices`，让 `Data/settings_store.json` 生成。

**B. 正式安装**

```powershell
winget install cjpais.Handy
# 或直接运行 Handy_0.10.3_x64-setup.exe（默认装到 %LOCALAPPDATA%\Handy，NSIS 支持 /PORTABLE 参数）
```

> 便携版的 autostart 是 Handy 自己写 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Handy = <exe 路径>`。之后如果移动了目录，用 Handy 设置面板关一次再开一次自启即可刷新。

### 4.2 下载模型

`huggingface.co` 在部分网络不可达；`hf-mirror.com` 可用（偶发 HEAD 502，`download_model.py` 会自动改用 Range GET 探测长度）。模型目录来自 Handy 内置的 `catalog.json`（`handy-computer/*-gguf`）。

**推荐默认：Qwen3-ASR-0.6B Q8_0（850 MB，中英混合最准，CPU ~5-8x 实时）**

```bash
python -X utf8 scripts/download_model.py ^
  --url https://hf-mirror.com/handy-computer/Qwen3-ASR-0.6B-gguf/resolve/e4e16599b900eb0cb36e524514756bb92eb092b7/Qwen3-ASR-0.6B-Q8_0.gguf ^
  --out D:/voice-input/handy-portable/Data/models/Qwen3-ASR-0.6B-Q8_0.gguf ^
  --sha256 f081b2d5e23bd669d92cc331d722a8a0681943b8e6f34b48996fd5c319b5acd8 ^
  --threads 16
```

**轻量：SenseVoiceSmall Q8_0（241 MB，CPU ~20x 实时，但中英混输易错）**

```bash
python -X utf8 scripts/download_model.py ^
  --url https://hf-mirror.com/handy-computer/SenseVoiceSmall-gguf/resolve/4a08b8e900b38a977e32eb08d5d0697d6e72ba04/SenseVoiceSmall-Q8_0.gguf ^
  --out D:/voice-input/handy-portable/Data/models/SenseVoiceSmall-Q8_0.gguf ^
  --sha256 6c759ee4c9748c9b3f7a5a60ca74f0f7e685fb9d45d1378fce7cfd62f59adf29 ^
  --threads 16
```

脚本做 16 线程 Range 分段下载 + 全文件 SHA256 校验；也可以直接在 Handy 的「模型」页点下载（它会自己走 HuggingFace 镜像回退 `blob.handy.computer`）。

**用你真实录音做的模型对比（30.4 s / 29.3 s / 3.8 s / 8.5 s / 2.3 s 共 5 段，同一台机器 CPU）**

| 模型（`--list-models` 可复制） | 大小 | CPU 实时倍率 | 「GitHub」 | 「全双工」 | 「skill」 | 总评 |
|---|---|---|---|---|---|---|
| **`Qwen3-ASR-0.6B` Q8_0** | 850 MB | 4.2~8.5x | ✅ GitHub（5/5） | ✅ 全双工 | ✅ skill（30s 段） | **推荐**：中英混合最稳，耗时约 30 s 音频 6~8 s |
| `cohere-transcribe-2.0` Q4_K_M | 1.4 GB | 4.5~7.5x | ✅ GitHub | ❌ 全双公 | ✅ Skill | 中文略逊（转路/全双公），英文很强 |
| `Qwen3-ASR-1.7B` Q4_K_M | 1.3 GB | 1.6~3.5x | ✅ GitHub | ✅ 全双工 | ❌ SQL | 最准但 CPU 慢一倍，30 s 要 8~10 s |
| `SenseVoiceSmall` Q8_0 | 241 MB | 10~14x | ❌ get up / get hub（0/5） | ❌ 全双攻 | ✅ skill | 最快，但中英术语明显不行 |
| `Fun-ASR-MLT-Nano-2512` Q8_0 | 891 MB | 2.7~4.3x | ❌ get up / get hub | ❌ 双工？ | ✅ skill | 不推荐（比 Qwen3 慢且不准） |
| `cohere-transcribe-2.0-nano` Q8_0 | 528 MB | 9.5~10.7x | ✅ GitHub | ❌ 全双弓 | ✅ Skill | 快且准，但把「转录」写成「转落」 |
| `nemotron-3.5-asr-streaming-0.6b` Q4_K_M | 496 MB | 9~13x | ❌ GTAP / GTHP | ❌ 语言/转写模型 | ❌ Redme/SQ | **真流式**，但中文错误率 18.9%，不推荐 |
| `Voxtral-Mini-4B-Realtime` Q4_K_M | 2.8 GB | 0.6~1.2x | ✅ GitHub | ✅ 全双工 | ✅ Skill | **真流式**，但 CPU 上比实时还慢（30 s 要 27 s） |
| `whisper-medium` / `whisper-small` | 469~504 MB | 慢 | — | — | — | 中文 13%~23% 错误率，不推荐 |

> 注：Qwen3-ASR 0.6B 在 Handy 目录中 zh 误差 7.57%、en 4.23%，是 zh+en 组合里可落地的最优点；测试里「磁盘 → 地盘」是中文同音误写，「全双工」写成「全双公」是 Qwen3-0.6B 的小瑕疵（1.7B 写对了）。

**中英混合专测（Cloud Code / streaming / 千问，用户原话 2 段）**：`Qwen3-ASR-1.7B` 与 `cohere-transcribe-2.0` 能写出 `Cloud Code` 的大小写；`Qwen3-ASR-0.6B` 内容对但输出小写 `cloud code`；`cohere-nano` / `Voxtral` 会把「千问」写成「签问」。完整逐字结果、耗时与复现命令见 **[docs/model-evaluation.md](docs/model-evaluation.md)**。

换模型后把 `configure_portable.py --model-id ... --model-filename ...` 重跑一次（或直接在 Handy 的「模型」页点选）。

### 4.3 写配置（一行脚本）

```bash
python -X utf8 scripts/configure_portable.py --portable-dir D:/voice-input/handy-portable
```

等价于在 Handy 设置面板里改这些项（全部写入 `Data/settings_store.json`）：

| 字段 | 值 | 说明 |
|---|---|---|
| `bindings.transcribe.current_binding` | `alt+shift` | 转写快捷键（见 §5.1 为什么不是「空格+V」） |
| `bindings.cancel.current_binding` | `escape` | 取消录音 |
| `transcribe_accelerator` | `cpu` | 强制 CPU，实测比 Vulkan 核显快 5 倍 |
| `selected_model` | `handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf` | 见 `handy --list-models` |
| `selected_language` / `chinese_script` | `zh` / `simplified` | 中文简体 |
| `paste_method` / `auto_submit` | `ctrl_v` / `false` | 自动 Ctrl+V 粘贴，但不自动回车 |
| `autostart_enabled` | `true` | 开机自启 |
| `start_hidden` / `show_tray_icon` | `true` / `true` | 启动隐藏主窗口到托盘 |
| `shortcut_activation` / `hold_threshold_ms` | `hold_or_toggle` / `300` | 按一下锁定，再按一下停止 |
| `always_on_microphone` / `lazy_stream_close` | `true` / `true` | **常驻麦克风流**：按键即录（3.6 ms），不再有 0.7~1.4 s 开流延迟 |
| `extra_recording_buffer_ms` | `400` | 松键后多录 400 ms，避免尾音被切 |
| `model_unload_timeout` | `never` | 模型常驻内存（0.3 s 加载 + 避免卸载后重新加载） |
| `overlay_style` | `live` | 实时字幕窗（仅在流式模型时显示 400×120 文字窗，非流式模型显示紧凑录音条） |
| `custom_words` | `GitHub, Claude Code, readme, skill, CLI` | 词汇提示，帮助中英混输 |

### 4.4 启动

```powershell
# 普通用户身份启动（不要用管理员终端，否则反而无法向普通窗口粘贴）
D:\voice-input\handy-portable\handy.exe
```

首次启动后它就会把 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Handy` 写进去，下次开机静默进入托盘。

### 4.5 在 Claude Code CLI 里使用

1. 鼠标点击 IDEA / Windows Terminal 里的 Claude Code CLI 提示框（让它成为前台窗口）
2. 按一下 **`Alt+Shift`** 开始录音（托盘 / 悬浮条会立即进入录音状态；已开 always-on 麦克风，**无需等待**，直接说）
3. 说完再按一下 **`Alt+Shift`** 停止
4. 约 0.5~7 秒后（取决于模型/时长）文字自动粘贴进提示框；**不会自动发送**，你检查后按 Enter

取消录音按 `Esc`。未开 always-on 麦克风时，第 2 步后需等 1~1.5 秒再说话（见 §5.2 / §5.3.2）。

---

## 5. 踩坑记录（核心方法论）

### 5.1 「空格+V」不能用，为什么是 `Alt+Shift`

Handy 注册全局快捷键走 [`handy-keys`](https://crates.io/crates/handy-keys)（`keyboard_implementation = handy_keys`，Handy 0.10.x 的 Windows 默认值），其 `Hotkey::from_str` 规则：

- 用 `+` 分隔，每段先尝试当**修饰键**：`ctrl` / `shift` / `alt` / `opt` / `win` / `super` / `cmd` 及左右变体（`ctrl_left`、`shift_right` 等）；
- **空格（`space`）不是修饰键**，只能当主键；
- 已经有一个主键后再出现另一个非修饰键 → `InvalidHotkeyFormat("Multiple keys specified")`。

所以「空格+V」这种「两个普通键」在任何配置里都注册不上。可行的替代：

- 三键组合（推荐 `alt+shift`：IDEA、终端、Windows 基本无默认占用；本机只装了一个中文输入法，`Alt+Shift` 不会触发输入法切换）
- 其他候选：`ctrl+alt+v` 会和 IntelliJ IDEA 的 Introduce Variable 冲突；`alt+v` 容易触发菜单助记
- 如果一定要「按住空格再按 V」，只能另起一个全局热键小程序把事件转发成 `handy.exe --toggle-transcription`，属于额外进程，未采用

Handy 设置界面里的快捷键录制器会**禁止**把「空格」录成修饰键；手改 `settings_store.json` 也会在启动校验时被重置为默认值。

### 5.2 纯修饰键快捷键的操作方式：轻按启停，不要按住

`alt+shift` 是 **modifier-only** 热键（`Hotkey { modifiers: SHIFT|OPT, key: None }`）。`handy-keys` 在修饰键不再匹配时发 `Released` 事件，Handy 的 `hide_or_toggle`（`hold_or_toggle`，阈值 `hold_threshold_ms=300`）逻辑是：

- 按下到松开 **< 300 ms** → 判定为 **tap** → **开始录音并锁定**；再按一次 → 停止
- 按住 **≥ 300 ms** → 判定为 hold → 松开就停

实测发现「按住说话」**不可靠**：WASAPI 麦克风流首次就绪要 **0.7~1.4 s**（冷启动更久），远大于 300 ms 阈值，按住 1 秒会被判成 tap，松开后录音反而还在锁着。所以统一使用：

> **按一下开始 → 说话 → 再按一下结束**

打开 `always_on_microphone` 后这个延迟已经消除：按键 → `Recording request accepted in 50µs` → `start completed in 3.6ms` → `Microphone is receiving samples; recording is ready`，不用再等 1~1.5 秒。日志里会明确写：`Tap (125ms) for 'transcribe': recording locked on until the next press`。

### 5.3 CPU 后端比核显 Vulkan 快 5 倍

同一段 8.4 s 中文音频、同一模型 SenseVoiceSmall Q8_0：

| `transcribe_accelerator` | 实际后端 | 耗时 |
|---|---|---|
| `cpu` | CPU (ggml-cpu-cascadelake) | **0.41 s**（20.5x） |
| `auto`（默认，会选 Vulkan） | Vulkan0 (AMD Radeon 780M) | 2.11 s（4.0x） |

AMD 核显共享内存走 Vulkan 不仅慢还多 1.2 s 模型加载。**没 NVIDIA 的机器直接设 `cpu`**。

### 5.3.1 实时字幕（真流式）为什么在中文场景不推荐

Handy 0.10.3 已经有**真流式**能力：模型 `supports_streaming=true` 时，`start_stream()` 会启动 `Live streaming transcription started`，并通过 `emit_stream_text(committed, tentative)` 把实时文本推到 `overlay_style=live` 的 400×120 字幕窗（`RecordingOverlay.tsx` 的 `.committed` / `.tentative` 两段）。实测了目录里全部流式模型：

| 流式模型 | 中文错误率（Handy 目录） | CPU 实测 | 结论 |
|---|---|---|---|
| `nemotron-3.5-asr-streaming-0.6b` | 18.87% | 9~13x 实时，30 s 音频 2.2~2.3 s | 真流式但中文差：GitHub→GTAP / GTHP，转录→转入 / 转落，readme→Redme，skill→SQ |
| `Voxtral-Mini-4B-Realtime-2602` | 10.41% | 0.6~1.2x 实时（30 s 音频要 25.7~27.5 s） | 真流式但 CPU 上比实时还慢，不可用 |
| `parakeet-unified-en-0.6b` / `moonshine-streaming-*` / `nemotron-speech-streaming-en-0.6b` | 仅英文 | — | 不支持中文 |

非流式模型里中文最好的是 Qwen3-ASR-0.6B / 1.7B、cohere-transcribe-2.0，它们不支持 streaming（Handy 对非流式模型走 `LiveDecode::Chunked`：边录边按停顿切块解码，但**不会**把中间块发给 overlay 显示）。所以当前最优解是 **Qwen3-ASR-0.6B + always-on 麦克风**：按下即录、松手后 0.6~7 s 出最终文本并粘贴；要看到实时字幕目前只能牺牲准确度换 nemotron 流式模型。

### 5.3.2 按键漏语音的修复：`always_on_microphone`

`always_on_microphone=true` + `lazy_stream_close=true` 后，Handy 启动时就打开麦克风流并保持；Alt+Shift 按下时不再走 0.7~1.4 s 的 WASAPI 开流，日志：

```
Microphone mode - always_on: true
Recording request accepted in 50.2µs; waiting for first microphone samples
TranscribeAction::start completed in 3.5681ms
Microphone is receiving samples; recording is ready
```

配合 `extra_recording_buffer_ms=400`（松键后多录 400 ms）和 `model_unload_timeout=never`（模型常驻），"按完键能立刻开始 / 不漏字"的三件套。注意 always-on 会让系统托盘常驻麦克风占用图标（属正常）。

### 5.4 Windows `Low Mandatory Level` 完整性标签坑（最隐蔽）

现象：从某个目录启动 Handy 后，日志出现

```
tray icon error: 拒绝访问。 (os error 5)
Failed to apply autostart setting (enabled=false): 拒绝访问。 (os error 5)
Integrity levels: foreground Level(8192), Handy Some(4096)
```

并且粘贴不进去（Handy 的 `foreground_window_is_elevated()` 检查判定 `Blocked`）。

原因：该目录被打了强制完整性标签 `Low Mandatory Level`（`icacls` 可见 `Mandatory Label\Low Mandatory Level:(I)(OI)(CI)(NW)`），目录下的 exe 都会以低完整性（`0x1000`）运行，而普通窗口是 Medium（`0x2000` / `Level(8192)`）；Windows 不允许低完整性进程向更高完整性窗口 `SendInput`，也不允许它写托盘/自启。

排查与验证：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_integrity.ps1 -Path D:\path\to\handy.exe
icacls D:\path\to\handy.exe | findstr /i "Mandatory"
```

修复：把整个便携目录复制到没有 Low 标签的普通目录（如 `D:\voice-input\`、`%LOCALAPPDATA%\Handy\`）再从那里启动。实测换目录后进程完整性恢复 `0x2000`，日志 `Integrity levels: foreground Level(8192), Handy Some(8192)`，粘贴成功。

### 5.5 其他小坑

- **IDEA 终端里 Ctrl+Space 是代码补全**：Handy 默认快捷键就是 `ctrl+space`，会和 IDE 冲突，改成 `alt+shift` 后正常。
- **转写完按回车有风险**：保持 `auto_submit=false`，由你在粘贴后确认发送。
- **通知弹窗抢焦点**：转写完成到粘贴之间（约 0.2~0.5 s）如果有系统通知/别的窗口抢走前台焦点，Ctrl+V 会贴到别处。重新聚焦 Claude Code 输入框再按一次快捷键即可；粘贴后先看一眼再回车。
- **`custom_words` 词汇提示**：把常说的中英术语加进 `custom_words`（Qwen3-ASR / Whisper 等模型生效，见 Handy 0.10.0 release notes）；实测对 GitHub / readme / skill / 全双工 有正向帮助。
- **`--transcribe-file` 的 WAV 格式**：Handy `--transcribe-file` 只接受 16 kHz / mono / 16-bit PCM WAV，其它格式会直接拒绝。
- **Qwen3-ASR 的速度提示**：Qwen3-ASR-0.6B 在 CPU 上约 5~8x 实时（30 s 音频 6~8 s 出文本），比 SenseVoiceSmall 的 20x 慢；对「准确度优先」（GitHub/readme/skill 等中英术语）值得。若只要最短等待，可切回 SenseVoiceSmall（`--model-id ... --model-filename ...`）并加 `custom_words`。
- **管理员终端**：不要用管理员身份运行终端（或者把 Handy 也以管理员运行），否则提示 `PasteBlockedElevated`。
- **不要挂在带 `Low` 标签的沙箱目录**：见 §5.4。
- **模型文件必须叫 catalog 里的文件名**：放在 `Data/models/<filename>` 下，`update_download_status` 按 filename 识别已下载（`Qwen3-ASR-0.6B-Q8_0.gguf` 等）。

---

## 6. 仓库内容

```
README.md                    本文档（方法论文档）
SKILL.md                     Claude Code Skill：让 agent 按固定流程帮你在新机器上装好/排查
LICENSE                      MIT
assets/
  voice-input-demo.gif       演示：Claude Code CLI 里按 Alt+Shift 说话 → 转写自动粘贴进输入框
scripts/
  download_model.py          多线程 Range 下载 + SHA256 校验（模型/大文件）
  configure_portable.py      给 Handy 便携版写推荐配置（快捷键/CPU/Qwen3-ASR 模型/always-on 麦克风/自启/隐藏托盘/custom_words）
  check_integrity.ps1        检查目录/文件的 Windows 完整性标签（Low Mandatory Level 排查）
  gen_test_wav.ps1           用 Windows SAPI 生成 16 kHz mono 16-bit 测试 WAV
  probe_terminal.ps1         终端式探针：逐字符回读，验证粘贴是否真的进了控制台
  ui_test_target.py          最小 Tk 粘贴目标窗口，验证粘贴内容
docs/
  verification.md            完整验证步骤与预期输出（可复现）
  model-evaluation.md        语音模型测评与对比（真实录音逐字结果 / 耗时 / 选型速查 / SHA256）
```

**不包含**：Handy 的源码/二进制/安装包、模型权重、任何个人路径/账号/密钥/录音。

## 7. 参考

- [cjpais/Handy](https://github.com/cjpais/Handy) — 语音转文字桌面应用（MIT）
- [handy-keys crate](https://crates.io/crates/handy-keys) — 跨平台全局快捷键库（Handy 默认键盘实现）
- [whisper.cpp](https://github.com/ggerganov/whisper.cpp) — 项目对比中提到的底层推理库
- [jamiepine/voicebox](https://github.com/jamiepine/voicebox) — 项目对比中排除的候选
- Handy 模型目录（内置 `catalog.json`，模型仓库 `huggingface.co/handy-computer/*-gguf`；国内可用 `hf-mirror.com` 镜像）

## 8. License

本仓库脚本与文档采用 [MIT License](LICENSE)。Handy 本身也是 MIT，版权归其作者所有；本仓库只是使用说明与配套小工具。
