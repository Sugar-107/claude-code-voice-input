# 复现验证步骤

环境：Windows 11 x64、AMD Ryzen 7 250 + Radeon 780M 核显、无 NVIDIA / 无 CUDA、31 GB RAM。
假设便携版目录为 `D:\voice-input\handy-portable`（下称 `<DIR>`），模型 `Qwen3-ASR-0.6B-Q8_0.gguf`（默认）与 `SenseVoiceSmall-Q8_0.gguf`（轻量）已放到 `<DIR>\Data\models\`。

所有命令在普通用户 PowerShell 中执行；`python` 需 3.x。

## 1. 安装包完整性

```powershell
# 官方 SHA256：GET https://api.github.com/repos/cjpais/Handy/releases/latest → assets[].digest
certutil -hashfile Handy_0.10.3_x64-setup.exe SHA256
# 期望 aefe94ed92b2caa89813827fbc08e230b2809edda9c381a0f7e576353d7d437a
```

解包后目录里应只有 `ggml-cpu-*.dll`、`ggml-vulkan.dll`、`ggml.dll`、`transcribe.dll`、`handy.exe` 及 VC runtime：
**没有** `cuda*` / `cudnn*` / `cublas*`。

## 2. 计算设备（确认无 CUDA，默认可用 Vulkan 核显 + CPU）

```powershell
cd <DIR>; .\handy.exe --list-devices
```

本次实测输出：

```
transcribe-cpp compute devices:
  index=0 kind=vulkan name=AMD Radeon (TM) Graphics vram=16526MB
  index=1 kind=cpu name=AMD Ryzen 7 250 w/ Radeon 780M Graphics         vram=32029MB
```

## 3. 模型列表与已安装标记

```powershell
.\handy.exe --list-models
```

`handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf` 与 `handy-computer/SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf` 前面应出现 `✓`。

## 4. 无头转写（CPU 后端，中文）

```powershell
# 生成 16 kHz mono 16-bit 测试 WAV（SAPI 中文音色）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\gen_test_wav.ps1 `
  -OutFile D:\voice-input\test-zh.wav `
  -Text "你好，这是一段中文语音输入测试，请帮我把刚才说的内容整理成一段话。" `
  -Voice "Microsoft Huihui Desktop"

# 默认模型 Qwen3-ASR-0.6B
.\handy.exe --transcribe-file D:\voice-input\test-zh.wav `
  --model handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf --json
# 轻量 SenceVoiceSmall 对照
.\handy.exe --transcribe-file D:\voice-input\test-zh.wav `
  --model handy-computer/SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf --json
```

本次实测（`transcribe_accelerator=cpu`）：

```json
// Qwen3-ASR-0.6B Q8_0
{"audio_secs":8.405,"best_ms":1151,"bound_backend":"CPU","load_ms":259,
 "model":"handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf",
 "rtf":7.30,"text":"你好，这是一段中文语音输入测试，请帮我把刚才说的内容整理成一段话。"}
// SenseVoiceSmall Q8_0
{"audio_secs":8.405,"best_ms":409,"bound_backend":"CPU","load_ms":88,
 "model":"handy-computer/SenseVoiceSmall-gguf/SenseVoiceSmall-Q8_0.gguf",
 "rtf":20.55,"text":"你好，这是一段中文语音输入测试，请帮我把刚才说的内容整理成一段话。"}
```

英文测试句（`gen_test_wav.ps1 -Text "Hello, this is a test of voice input with Handy and Claude Code." -Voice "Microsoft Zira Desktop"`）Qwen3-ASR-0.6B 输出 `Hello, this is a test of voice input with Handy and Claude Code.`（4.65 s 音频 0.765 s，6.1x）。

日志会写 `qwen3_asr: using cpu backend (strict)` / `sensevoice: using cpu backend (strict)`、`Loaded ... (requested Cpu, ... bound backend 'CPU', ...)`。

对照：`auto` 会走 `bound_backend: "Vulkan0"` 且 `best_ms` 约 2117（SenseVoiceSmall）。

## 5. 全局快捷键注册

启动 `handy.exe` 后查 `<DIR>\Data\logs\handy.log`：

```
Registered handy-keys shortcut: transcribe -> Hotkey { modifiers: Modifiers(SHIFT_LEFT | OPT_LEFT | SHIFT_RIGHT | OPT_RIGHT), key: None }
handy-keys shortcuts initialized
```

## 6. 端到端：快捷键 → 录音 → 转写 → 粘贴

没有真人对着麦克风时，用「扬声器播放 + 机身麦克风拾音」模拟（本次就是这么做的）：

1. 生成一个音量足够大的 16 kHz WAV（SAPI 输出峰值可能偏小，可把样本线性放大到接近满幅再保存）。
2. 启动粘贴目标窗口并置前台：
   ```powershell
   python -X utf8 scripts\ui_test_target.py --out D:\voice-input\target-log.txt
   ```
   或更真实的终端探针：
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\probe_terminal.ps1 -OutFile D:\voice-input\probe-out.txt
   ```
3. 按 `Alt+Shift` 开始录音（`always_on_microphone=true` 时无需等待；未开时等 2 秒让麦克风流就绪）→ 播放 WAV 2~3 遍 → 再按 `Alt+Shift` 停止。
   （模拟按键可用 `user32.keybd_event`：Alt down → Shift down → Shift up → Alt up，Shift 按住约 120 ms。）
4. 检查：
   - `logs/handy.log`：`Microphone mode - always_on: true` → `Recording request accepted in ~50µs` → `TranscribeAction::start completed in ~4ms`（常驻麦克风生效）
   - `Recording stopped and samples retrieved ... sample count: N`（N > 0）
   - `Transcription completed in ... for ...s of audio`
   - `Integrity levels: foreground Level(8192), Handy Some(8192)`（两者同级，不 Blocked）
   - `Using paste method: CtrlV` → `Text pasted successfully in ~228ms`
   - 目标窗口日志 / 终端探针文件里出现转写文本。
   - `<DIR>\Data\history.db` 表 `transcription_history` 最新一行有同一段文本。

## 7. 开机自启 + 隐藏到托盘

写入配置（`autostart_enabled=true`、`start_hidden=true`、`show_tray_icon=true`）并启动 Handy 一次后：

```powershell
(Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run").Handy
# → <DIR>\handy.exe

(Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run").Handy
# → 2,0,0,0,0,0,0,0,0,0,0,0   （首字节 2 = 已启用）

# 主窗口可找到但不可见（隐藏到托盘）
```

## 8. 完整性级别检查

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_integrity.ps1 -Path <DIR>\handy.exe
```

期望 `No Low Mandatory Level label found`。若为 `Low`：见 README §5.4，换目录。

## 9. 实时（流式）能力实测

流式模型在 `logs/handy.log` 会出现：

```
Live preview: model '.../nemotron-3.5-asr-streaming-0.6b-Q4_K_M.gguf' arch='parakeet' ... supports_streaming=true
Live streaming transcription started (model '...', backend 'CPU')
overlay 'streaming': set_size=... (400x120 实时字幕窗)
```

但实测中文错误率高（见 README §4.2 对比表），当前推荐用非流式的 Qwen3-ASR-0.6B。非流式模型走的是：
`Live long-form chunking started (model '...')` → 停止后 `Decoded long-form chunk 1 (Xs of audio) in Ys`。
