# 语音模型测评与对比（Windows 11 / AMD 核显 / 无 CUDA）

> 本文档记录在**同一台真实机器**（Windows 11 x64、AMD Ryzen 7 250 8C/16T、AMD Radeon 780M 核显、31 GB RAM、**无 NVIDIA / 无 CUDA**）上，用 **Handy 0.10.3 的 `--transcribe-file --json`** 对 Handy 内置目录里的候选语音模型做的实测对比。
>
> **为什么要做这份测评**：Handy 目录里的"准确度评分"是基于公开数据集的平均分，但实际语音里中英混说（如 `streaming`、`Cloud Code`、`千问`、`ASR 0.6B`）时，不同模型差距很大；不同机器的 CPU 速度也差很多。下面全部是**真实录音 + 真实耗时**。
>
> 测试音频：Handy 录下的真实中文/中英混合语音（16 kHz mono 16-bit，时长 1.2s ~ 30.4s），外加 TTS 生成的标准中英文测试句。

## 一句话结论

- **中文 + 中英混合，CPU 上综合最优：`Qwen3-ASR-0.6B` Q8_0**（850 MB，4~8x 实时，绝大多数词正确，中英混说基本能转对）。
- **想要中文/中英混合最准（尤其是英文大小写）：`Qwen3-ASR-1.7B` Q4_K_M**（1.3 GB，2~3.5x 实时）或 **`cohere-transcribe-2.0` Q4_K_M**（1.4 GB，4.5~7.5x 实时），但机器慢时等待更久。
- **纯英文或追求最快：`SenseVoiceSmall` Q8_0**（241 MB，20x 实时）——中文快但会把 GitHub 写成 get up / get hub，中英混说不推荐。
- **真流式（边录边出字）：暂不推荐中文场景**——带 streaming 的两个中文模型 `nemotron-3.5-asr-streaming-0.6b`（18.9% 中文错误率、中英词全写坏）和 `Voxtral-Mini-4B-Realtime`（CPU 0.6~1.2x、流式模式中文输出成英文）实测都不行。
- **没有 GPU/CUDA 不要选 `whisper-large-*` / `whisper-medium` / `Breeze-ASR-25`**：CPU 1~2x 实时，且中文不如上面几个。
- **`auto`（Vulkan 核显）比 `cpu` 慢约 5 倍**（Linux/Windows 上默认 `auto` 会挑 Vulkan 核显）：`transcribe_accelerator=cpu`。

## 1. 测试环境

| 项 | 值 |
|---|---|
| OS | Windows 11（x64） |
| CPU | AMD Ryzen 7 250（8 核 16 线程） |
| GPU | AMD Radeon 780M 核显（共享内存 16 GB），**无 NVIDIA / 无 `nvidia-smi`** |
| RAM | 31.3 GB |
| Handy | v0.10.3（cjpais/Handy，x64-setup.exe，SHA256 与 release digest 一致；安装包**不含任何 cuda/cudnn/cublas 库**） |
| 后端 | `transcribe_accelerator=cpu`（除非特别标注 Vulkan） |
| 测试法 | `handy.exe --transcribe-file <16k mono wav> --model <id> --json` → `best_ms` / `rtf` / `text` |

> rtf = `audio_secs / best_ms * 1000`，越大越快；rtf ≥ 1 表示转写比录音快。

## 2. 候选模型全表（Handy 内置 catalog，支持中文的 ASR）

| 模型 id（`handy --list-models` 可复制） | 参数 | 大小(Q4/Q8) | catalog zh 误差 | catalog en 误差 | CPU rtf（catalog） | 支持 streaming | 一句话 |
|---|---|---|---|---|---|---|---|
| `Qwen3-ASR-1.7B` | 2.0B | 1.3 GB / 2.2 GB | **7.14%** | 3.23% | 2.47 | ❌ | 最准，慢 |
| `cohere-transcribe-2.0` | 2.1B | 1.4 GB / 2.4 GB | 7.63% | 3.27% | 5.09 | ❌ | 准，中速 |
| `Qwen3-ASR-0.6B` | 782M | 590 MB / 850 MB | 7.57% | 4.23% | 5.30 | ❌ | **均衡首选** |
| `Fun-ASR-MLT-Nano-2512` | 830M | 557 MB / 891 MB | 7.33% | 5.02% | 5.47 | ❌ | 中英混合一般 |
| `cohere-transcribe-2.0-nano` | 456M | 335 MB / 528 MB | 10.04% | 4.05% | **18.93** | ❌ | 快，中文偶尔写错 |
| `SenseVoiceSmall` | 234M | 146 MB / 241 MB | 10.12% | 7.14% | **19.7** | ❌ | 最快，英文词差 |
| `Voxtral-Mini-4B-Realtime-2602` | 4.4B | 2.8 GB / 4.7 GB | 10.41% | 6.27% | 0.585 | ✅ | 实时但太慢/流式中文崩 |
| `nemotron-3.5-asr-streaming-0.6b` | 638M | 496 MB / 751 MB | 18.87% | 7.9% | 10.59 | ✅ | 实时但中文不可用 |
| `whisper-large-v3` / `-turbo` | 1.5B / 809M | 1.0 / 0.7 GB | 7.98% / 8.50% | 4.03% / 4.38% | 0.97 / 1.43 | ❌ | CPU 太慢 |
| `Breeze-ASR-25` | 1.5B | 1.0 GB | 8.10% | 4.14% | 0.96 | ❌ | 台湾国语，不推荐 |
| `whisper-medium` | 764M | 504 MB | 13.13% | 4.64% | 1.93 | ❌ | 中文差、慢 |
| `whisper-small` / `whisper-base` | 242M / 73M | 172 MB / — | 23.06% / 36.21% | 6.51% / 9.88% | 慢 | ❌ | 中文太差，不推荐 |
| `moonshine-tiny-zh` / `moonshine-base-zh` | 27M / 62M | — | 13.88% / 17.79% | — | — | ❌ | 小但中文差 |

> 说明：`cohere-transcribe-2.0` 中文准确度接近 Qwen3-1.7B，但实测大小写/标点习惯不同；`Fun-ASR-MLT-Nano` 在标准 TTS 句子上和 Qwen3 差不多，但真实中英混说录音明显差一截（见 §3）。表中 CPU rtf 来自 Handy 目录 `results.*.performance.cpu`（基于 30s 样本、同代硬件），仅作相对参考。

## 3. 实测 A：真实录音逐字对比（5 段真实语音）

录音（16 kHz mono，来自 Handy 真实使用）时长：30.4s、29.3s、3.8s、8.5s、2.3s。下表是各模型输出里的关键点（其余中文句子各模型基本都对）。

| 模型 | 30.4s 段里的「GitHub」 | 29.3s 段的「全双工/离线」 | 3.8s 段 | 2.3s 段 | 30.4s 耗时（CPU） | 29.3s 耗时（CPU） |
|---|---|---|---|---|---|---|
| **Qwen3-ASR-0.6B Q8** | ✅ GitHub ×5 | ✅ 全双工 | ✅ | 一般 | 7.29s（4.2x） | 5.89s（5.0x） |
| `Qwen3-ASR-1.7B` Q4 | ✅ GitHub | ✅ 全双工 | ✅ | ✅ | 9.51s（3.2x） | 8.38s（3.5x） |
| `cohere-transcribe-2.0` Q4 | ✅ GitHub | ❌ 全双公 | ✅ | ❌ | 4.06s（7.5x） | 3.93s（7.5x） |
| `cohere-transcribe-2.0-nano` Q8 | ✅ GitHub | ❌ 全双弓 | ✅ | ❌ | 3.13s（9.7x） | 2.73s（10.8x） |
| `SenseVoiceSmall` Q8 | ❌ get up / get hub | ❌ 全双攻 | ✅ | ❌ | 2.17s（14x） | 2.04s（14.3x） |
| `Fun-ASR-MLT-Nano-2512` Q8 | ❌ get up / get hub | ❌ 双工？ | ✅ | ❌ | 8.05s（3.8x） | 6.76s（4.3x） |
| `nemotron-3.5-asr-streaming-0.6b` Q4 | ❌ GTAP | ❌ 语言/转写模型 | ✅ | ❌ | 2.24s（13.6x） | 2.29s（12.8x） |
| `Voxtral-Mini-4B-Realtime` Q4 | ✅ GitHub | ❌ 转路/全双公 | ❌ 丢失「很快的」 | ❌ | 25.7s（1.18x） | 27.5s（1.07x） |

> Qwen3-0.6B 也会把「磁盘」写成「地盘」（同音），但英文专有名词正确率最高；Qwen3-1.7B 几乎全对（30s→9.5s，17.5s→2.06s）。

## 4. 实测 B：真实中英混合录音（2 段）

录音 A（13.3 s）：「…这个千问三这个 ASR 零点六 B 在转译的时候，尤其是 **Cloud Code**、Cloud 的时候，它容易转错。」
录音 B（12.5 s）：「但是这个模型好像就是中英混合的时候转译会出问题，比如说我说 **"streaming"** 啊，说 **"cloud code"**，说这个 **"千问"** 的时候，它转译会有一些问题。」

| 模型 | 录音 A（含 Cloud Code） | 录音 B（含 streaming / cloud code / 千问） | 耗时 A / B |
|---|---|---|---|
| **Qwen3-ASR-0.6B** | `尤其是cloud code cloud的时候`（小写） | `说"streaming"啊，说"cloud code"，说这个"千问"`（全对，小写） | 1.87s / 2.33s |
| **Qwen3-ASR-1.7B** | `尤其是 Cloud Code Cloud 的时候` ✅ | `说 streaming 啊，说 cloud code，说这个千问` ✅ | 10.08s / 2.94s |
| `cohere-transcribe-2.0` | `尤其是Cloud Code Cloud的时候` ✅（ASR 写成 AS呃ASR） | `说streaming啊,说cloud code,说这个千问` ✅ | 2.73s / 8.50s |
| `cohere-transcribe-2.0-nano` | `Cloud Code的Cloud` | `签问` ❌ | 1.49s / 0.90s |
| `Fun-ASR-MLT-Nano-2512` | `cloud code cloud`（小写） | `Streaming`、`cloud code`、`千问` ✅ | 2.51s / 2.43s |
| `Voxtral-Mini-4B-Realtime`（batch 模式） | `cloud codecloud`（无标点） | `签问` ❌ | 13.04s / 18.83s |

**结论**：
- 对 `Cloud Code` 的大小写与拼写，`Qwen3-ASR-1.7B` / `cohere-transcribe-2.0` 最好；`Qwen3-ASR-0.6B` 内容对但输出小写 `cloud code`。
- **`custom_words` 可纠偏**：实测在 Qwen3-ASR-0.6B 上加 `custom_words=["GitHub","Claude Code","readme","skill","全双工","转录","CLI"]` 后，之前把 GitHub 写成 get up 的 0.6B 输出稳定为 `GitHub`（但仍不会改名为 `Cloud Code` 的大小写，因为词表里没加；加上即可）。Qwen3-ASR 系列都吃 `custom_words`（Handy 0.10.0 release notes 明确「Qwen3 ASR, Granite and others now get your custom words directly」）。
- 中英混合想更稳，也可以直接换 `Qwen3-ASR-1.7B`——代价是 13s 音频约 10s，长句体验变慢。

## 5. 实测 C：真流式（streaming）模型

Handy 只对 `capabilities.streaming=true` 的模型显示实时字幕：`Live streaming transcription started` + 400×120 live overlay（`overlay_style=live` 时），实时文本通过 `emit_stream_text(committed, tentative)` 推送。

| 模型 | CPU 吞吐 | Vulkan 核显 | 实时字幕 | 中文结果 |
|---|---|---|---|---|
| `nemotron-3.5-asr-streaming-0.6b` Q4 | 6.5~7x 实时（`Live preview perf` 日志） | — | ✅ 400×120 字幕窗正常弹出、`committed_audio` 持续推进 | ❌ 标准句→「那你如何还照这个产业吗?」；16s 录音→「AS206B 没有这个命的这个模式吗? 四吹我需要四吹命模式」；catalog zh 误差 18.87% |
| `Voxtral-Mini-4B-Realtime` Q4 | 0.73x（16.2s 要 22.2s） | 1.27x（16.2s 要 12.8s，加载另 7.1s） | ✅ 字幕窗出现 | ❌ 流式路径输出成英文 `"Definitely, we all from that era. Oh yeah."`（语言设为 zh）；batch 转写中文可读但丢标点、把「千问」写成「签问」 |

**结论**：Handy 0.10.3 上，中文 + 实时字幕**目前没有可用模型**：
- 0.6B 级流式模型（nemotron）速度快但中文错误率接近 19%，中英混合词（ASR、streaming）全写坏；
- 4.4B 的 Voxtral 在 CPU 上 0.6~1.2x（比实时还慢），Vulkan 核显 1.2x 勉强跟上，但流式模式中文会变英文。

替代方案：用非流式的 `Qwen3-ASR-0.6B`，配合 Handy 的常驻麦克风设置（`always_on_microphone=true` + `lazy_stream_close=true` + `extra_recording_buffer_ms=400` + `model_unload_timeout=never`）做到「按下 Alt+Shift 立刻可说话（~3.6 ms 就绪）、说完 0.3~3 s 出准确文本并 Ctrl+V 粘贴」。

## 6. Vulkan（核显） vs CPU

| 模型 / 音频 | 后端 | `best_ms` | rtf |
|---|---|---|---|
| SenseVoiceSmall Q8，8.4s | **CPU** | **0.41 s** | 20.5x |
| SenseVoiceSmall Q8，8.4s | Vulkan0（Radeon 780M） | 2.11 s（另 +1.2s 加载） | 4.0x |
| Voxtral-Mini-4B Q4，16.2s | CPU | 22.2 s | 0.73x |
| Voxtral-Mini-4B Q4，16.2s | Vulkan0 | 12.8 s（另 +7.1s 加载） | 1.27x |

> 小模型（<1B）走 CPU 快得多；只有 4B+ 且 stream 的 Voxtral 在核显上才比 CPU 快。**没 NVIDIA 的机器默认 `transcribe_accelerator=cpu`**。

## 7. 怎么选（速查表）

| 你的需求 | 选这个 | 备注 |
|---|---|---|
| 中文日常听写 + 中英混合，CPU 无显卡 | **`Qwen3-ASR-0.6B` Q8_0** | 850 MB；4~8x 实时；`custom_words` 加常用英文词可进一步纠偏 |
| 最准（能接受 2~3x 慢） | `Qwen3-ASR-1.7B` Q4_K_M | 1.3 GB；13s→10s；Cloud Code 等大小写正确 |
| 又快又比较准 | `cohere-transcribe-2.0-nano` Q8_0 | 528 MB；~19x；但「转录」偶尔写成「转落」 |
| 纯英文、最快 | `SenseVoiceSmall` Q8_0 / `parakeet-unified-en-0.6b` | 中文场景不推荐 |
| 想要实时字幕 | 暂时没有中文可用的（等 Handy 适配 Qwen3 streaming 或新流式模型） | 非流式 + always-on 麦克风是最接近的体验 |

## 8. 复现命令

```powershell
# 列出本机模型 id
<DIR>\handy.exe --list-models

# 用某段 16k mono 16-bit WAV 对比多个模型（依次执行）
<DIR>\handy.exe --transcribe-file D:\path\rec.wav --model handy-computer/Qwen3-ASR-0.6B-gguf/Qwen3-ASR-0.6B-Q8_0.gguf --json
<DIR>\handy.exe --transcribe-file D:\path\rec.wav --model handy-computer/Qwen3-ASR-1.7B-gguf/Qwen3-ASR-1.7B-Q4_K_M.gguf --json
<DIR>\handy.exe --transcribe-file D:\path\rec.wav --model handy-computer/cohere-transcribe-2.0-gguf/cohere-transcribe-2.0-Q4_K_M.gguf --json
```

输出字段：`audio_secs`、`best_ms`（最快一次推理耗时）、`rtf`、`bound_backend`（`CPU`/`Vulkan0`）、`text`。完整命令与校验见 [verification.md](verification.md)。

## 9. 下载与校验（防篡改）

所有模型均来自 Handy 内置 catalog（仓库 `huggingface.co/handy-computer/*-gguf`，国内用 `hf-mirror.com` 镜像），下载脚本 `scripts/download_model.py --url ... --out ... --sha256 ... --threads 16` 会做 16 线程 Range 分段 + 全文件 SHA256 校验。常用模型 SHA256：

| 文件 | 大小 | SHA256 |
|---|---|---|
| `Qwen3-ASR-0.6B-Q8_0.gguf` | 850,423,456 | `f081b2d5e23bd669d92cc331d722a8a0681943b8e6f34b48996fd5c319b5acd8` |
| `Qwen3-ASR-1.7B-Q4_K_M.gguf` | 1,319,830,496 | `b7afe3674f653fa84f712ed2440353c6e7cf7f93697fef76b05a26538b24844e` |
| `cohere-transcribe-2.0-Q4_K_M.gguf` | 1,404,711,296 | `27ce7f9d9a69bf00353e8d69a17a4a79f070fad993a3e836ab76514589da8890` |
| `cohere-transcribe-2.0-nano-Q8_0.gguf` | 527,797,280 | `2afb16bce03e75f2c25aefc3dbc0eaba8734a98a6ddb3bba50147d6b6fcbcd89` |
| `SenseVoiceSmall-Q8_0.gguf` | 252,684,608 | `6c759ee4c9748c9b3f7a5a60ca74f0f7e685fb9d45d1378fce7cfd62f59adf29` |
| `Fun-ASR-MLT-Nano-2512-Q8_0.gguf` | 891,271,232 | `d12476d8d9f2baa0ebf738fa955fa05ed33a654f1567289033a810c45d9d9002` |
| `nemotron-3.5-asr-streaming-0.6b-Q4_K_M.gguf` | 495,831,520 | `41c99fa5fb6f3d35f68e79adc3e755eca2232a8d921178bd647b71194792b8fd` |
| `Voxtral-Mini-4B-Realtime-2602-Q4_K_M.gguf` | 2,830,493,984 | `39dc1f65539373a406edea7490505822d77c12edff521744678717eef4da4723` |

> 本页所有模型均已于 2026-12-20 在测试机上用 SHA256 校验通过。测试音频为个人录音，未随仓库公开；复现时用你自己的 16k mono WAV 即可。
