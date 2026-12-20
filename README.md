# claude-code-voice-input

在 **Windows 11 + 无 NVIDIA/CUDA（AMD 核显即可）** 的机器上，给 **Claude Code CLI** 加上系统级离线语音输入的一套可复用方法：

> 全局快捷键说话 → 本地模型离线转写 → 自动 Ctrl+V 粘贴进当前聚焦的输入框（Claude Code CLI 终端提示框）→ 你确认后按回车发送。

不绑定账号、不联网转写、不需要任何 API Key。核心程序是开源项目 [cjpais/Handy](https://github.com/cjpais/Handy)（MIT），本仓库只沉淀**选型依据、配置方法、实测踩坑和几个验证/配置小脚本**，**不搬运** Handy 的源码或安装包。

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
| 模型 | `SenseVoiceSmall-Q8_0.gguf`（241 MB，支持中文/英文/日韩/粤语），SHA256 校验一致 |
| 转写速度（CPU 后端） | 中文 8.4 s 音频 → 0.41 s（**~20x 实时**）；英文 4.65 s → 0.24 s（~19x）；28 s 长音频 → 1.57 s（~18x） |
| 默认 `auto`（Vulkan 核显） | 同一段 8.4 s 音频要 2.1 s（~4x）——**核显反而更慢**，建议强制 `cpu` |
| 中文准确度 | TTS 测试句「你好，这是一段中文语音输入测试，请帮我把刚才的内容整理成一段话。」**逐字一致** |
| 全局快捷键 | `alt+shift` 注册成功：`Registered handy-keys shortcut: transcribe -> Hotkey { modifiers: Modifiers(SHIFT_LEFT \| OPT_LEFT \| SHIFT_RIGHT \| OPT_RIGHT), key: None }` |
| 粘贴链路 | 扬声器播放语音 → 机身麦克风拾音 → Handy 录音 → CPU 转写 → Ctrl+V；日志 `Text pasted successfully in 228ms`，新开的中文控制台窗口逐字符回读到了粘贴的中文 |
| 开机自启 + 隐藏托盘 | `autostart_enabled=true` 后 Handy 自己写入 `HKCU\...\Run`；`start_hidden=true` 后主窗口 `visible=False`，仅托盘驻留 |

复现步骤见 [docs/verification.md](docs/verification.md)。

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

`huggingface.co` 在部分网络不可达；`hf-mirror.com` 可用。模型目录来自 Handy 内置的 `catalog.json`（`handy-computer/*-gguf`）。以 SenseVoiceSmall Q8_0 为例（241 MB）：

```bash
python -X utf8 scripts/download_model.py ^
  --url https://hf-mirror.com/handy-computer/SenseVoiceSmall-gguf/resolve/4a08b8e900b38a977e32eb08d5d0697d6e72ba04/SenseVoiceSmall-Q8_0.gguf ^
  --out D:/voice-input/handy-portable/Data/models/SenseVoiceSmall-Q8_0.gguf ^
  --sha256 6c759ee4c9748c9b3f7a5a60ca74f0f7e685fb9d45d1378fce7cfd62f59adf29 ^
  --threads 16
```

脚本做 16 线程 Range 分段下载 + 全文件 SHA256 校验；不放心的也可以直接在 Handy 的「模型」页点下载（它会自己走 HuggingFace 镜像回退 `blob.handy.computer`）。

其他可选模型（Handy 目录里的准确度/说明）：

| 模型 id（`--list-models` 里可复制） | 参数 | 中文说明 | 选型建议 |
|---|---|---|---|
| `.../SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf` | 234M | 10.12% 错误率，任何机器秒出结果 | **CPU 首选**，本仓库默认 |
| `.../Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf` | 782M | 7.57%，「Best for Chinese, Cantonese」 | 想要中文更准时可换（850 MB，CPU 也能跑） |
| `.../Fun-ASR-MLT-Nano-2512-gguf/...-Q8_0.gguf` | 830M | 7.33% | 备选 |
| `.../whisper-medium-gguf/whisper-medium-Q8_0.gguf` | 764M | 13.13%，「may run a bit slow」 | 不推荐，CPU 慢 |
| `whisper-small` / `whisper-base` 等 | 小 | 23% / 36% | 中文准确度太差，不推荐 |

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
| `selected_model` | `handy-computer/SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf` | 见 `handy --list-models` |
| `selected_language` / `chinese_script` | `zh` / `simplified` | 中文简体 |
| `paste_method` / `auto_submit` | `ctrl_v` / `false` | 自动 Ctrl+V 粘贴，但不自动回车 |
| `autostart_enabled` | `true` | 开机自启 |
| `start_hidden` / `show_tray_icon` | `true` / `true` | 启动隐藏主窗口到托盘 |
| `shortcut_activation` / `hold_threshold_ms` | `hold_or_toggle` / `300` | 按一下锁定，再按一下停止 |

### 4.4 启动

```powershell
# 普通用户身份启动（不要用管理员终端，否则反而无法向普通窗口粘贴）
D:\voice-input\handy-portable\handy.exe
```

首次启动后它就会把 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\Handy` 写进去，下次开机静默进入托盘。

### 4.5 在 Claude Code CLI 里使用

1. 鼠标点击 IDEA / Windows Terminal 里的 Claude Code CLI 提示框（让它成为前台窗口）
2. 按一下 **`Alt+Shift`** 开始录音（托盘 / 悬浮条会出现录音状态）
3. **等 1~1.5 秒**再说话（WASAPI 麦克风流首次打开需要 0.7~1.4 s，见 §5.2）
4. 说完再按一下 **`Alt+Shift`** 停止
5. 约 0.5 秒后文字自动粘贴进提示框；**不会自动发送**，你检查后按 Enter

取消录音按 `Esc`。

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

> **按一下开始 → 等 1~1.5 秒 → 说话 → 再按一下结束**

日志里会明确写：`Tap (125ms) for 'transcribe': recording locked on until the next press`。

### 5.3 CPU 后端比核显 Vulkan 快 5 倍

同一段 8.4 s 中文音频、同一模型 SenseVoiceSmall Q8_0：

| `transcribe_accelerator` | 实际后端 | 耗时 |
|---|---|---|
| `cpu` | CPU (ggml-cpu-cascadelake) | **0.41 s**（20.5x） |
| `auto`（默认，会选 Vulkan） | Vulkan0 (AMD Radeon 780M) | 2.11 s（4.0x） |

AMD 核显共享内存走 Vulkan 不仅慢还多 1.2 s 模型加载。**没 NVIDIA 的机器直接设 `cpu`**。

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
- **管理员终端**：不要用管理员身份运行终端（或者把 Handy 也以管理员运行），否则提示 `PasteBlockedElevated`。
- **不要挂在带 `Low` 标签的沙箱目录**：见 §5.4。
- **模型文件必须叫 catalog 里的文件名**：放在 `Data/models/<filename>` 下，`update_download_status` 按 filename 识别已下载（`SenseVoiceSmall-Q8_0.gguf` 等）。

---

## 6. 仓库内容

```
README.md                    本文档（方法论文档）
SKILL.md                     Claude Code Skill：让 agent 按固定流程帮你在新机器上装好/排查
LICENSE                      MIT
scripts/
  download_model.py          多线程 Range 下载 + SHA256 校验（模型/大文件）
  configure_portable.py      给 Handy 便携版写推荐配置（快捷键/CPU/模型/自启/隐藏托盘）
  check_integrity.ps1        检查目录/文件的 Windows 完整性标签（Low Mandatory Level 排查）
  gen_test_wav.ps1           用 Windows SAPI 生成 16 kHz mono 16-bit 测试 WAV
  probe_terminal.ps1         终端式探针：逐字符回读，验证粘贴是否真的进了控制台
  ui_test_target.py          最小 Tk 粘贴目标窗口，验证粘贴内容
docs/
  verification.md            完整验证步骤与预期输出（可复现）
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
