<style>
a {
 text-decoration: none;
 color: #464feb;
}
tr th, tr td {
 border: 1px solid #e6e6e6;
}
tr th {
 background-color: #f5f5f5;
}
</style>

好的，以下是完整的文档内容（Markdown 格式），你可以直接复制到 Word / 飞书 / Notion 使用：

---

# 基于 FunASR 的本地会议录音识别系统架构设计方案

**CPU 平台本地化部署版 · 含 Fun-ASR-Nano 升级**

| 项目   | 内容                                 |
| ---- | ---------------------------------- |
| 文档版本 | V 1.1                              |
| 编制日期 | 2026-04-22                         |
| 编制部门 | Quality Dept — CREMER Wuxi         |
| 变更说明 | 引入 Fun-ASR-Nano-2512 作为首选 ASR 核心模型 |
| 文档状态 | 正式发布                               |

---

## 📋 V1.1 版本更新说明

| 更新项      | V1.0 原内容               | V1.1 更新内容                                      |
| -------- | ---------------------- | ---------------------------------------------- |
| ASR 核心模型 | Paraformer-large（单一选项） | Fun-ASR-Nano-2512（首选）+ Paraformer-large（高吞吐备用） |
| 模型选型章节   | 单一模型说明                 | 新增 3 款模型横向对比表，含远场噪声、中英混合维度                     |
| 双模型策略    | 未涉及                    | 新增双模型部署建议（质量优先 vs 吞吐优先）                        |
| 部署代码示例   | 以 paraformer-zh 为例     | 更新为 Fun-ASR-Nano-2512，含 hub="ms" 国内加速          |
| 实施路线     | Week2 模型优化             | 增加 Fun-ASR-Nano vs Paraformer 对比测试任务           |

> ⚠️ 文档中所有 **【V1.1 新增/更新】** 标注处为本次变更内容，其余章节与 V1.0 保持一致。

---

## 目录

- 第 1 节　项目背景与目标
- 第 2 节　系统总体架构
- 第 3 节　模型组件设计【V1.1 重点更新】
- 第 4 节　详细处理流程
- 第 5 节　热词定制方案
- 第 6 节　硬件配置建议
- 第 7 节　部署方案【V1.1 代码更新】
- 第 8 节　输出格式设计
- 第 9 节　可选扩展——LLM 会议摘要
- 第 10 节　实施路线图【V1.1 更新】
- 第 11 节　风险与应对

---

## 1　项目背景与目标

### 1.1　背景说明

在工厂质量管理日常工作中，会议录音转写是制作会议纪要、追踪 CAPA 行动项的重要环节。传统云端语音识别方案存在以下痛点：

- 数据上传至第三方服务器，存在商业机密与数据合规风险；
- 网络依赖性强，弱网或断网环境下服务不可用；
- 按时长计费，大规模使用成本较高；
- 对 CAPA、WCM、RFT 等行业专业术语识别准确率低；
- 中英文混合发言场景（如 "CAPA closed"、"WCM audit passed"）处理能力有限。

本方案基于阿里巴巴达摩院开源的 FunASR 框架（V1.1 版本引入最新 Fun-ASR-Nano 模型），在企业内部 CPU 服务器上实现全流程本地化部署，数据全程不出设备，兼顾隐私安全与识别精度。

### 1.2　设计目标

- **【本地化】**：全程离线运行，音频数据不上传任何外部服务器；
- **【中英混合】**：支持中文、英文及中英混合发言的高精度识别（Fun-ASR-Nano 专项优化）；
- **【说话人分离】**：自动识别并标注会议中不同说话人（CAM++ 模型）；
- **【专业热词】**：支持 CAPA / WCM / RFT / SOP 等质量术语的定制热词库；
- **【CPU 友好】**：无需 GPU，通过模型选型与 ONNX INT8 量化在普通服务器上达到实用速度；
- **【结构化输出】**：生成带时间戳、说话人标注的文本，支持导出 Word / TXT / JSON；
- **【可扩展】**：预留 LLM 接口，后续可对接 Qwen2.5 本地模型自动生成会议纪要。

### 1.3　适用场景

| 场景             | 说明             | 录音时长参考    |
| -------------- | -------------- | --------- |
| 质量例会 / CAPA 评审 | 追踪行动项，生成会议纪要   | 30–90 分钟  |
| 内外部审核记录        | 审核问答记录，支持合规存档  | 60–180 分钟 |
| 培训会议           | 培训内容转写，形成培训记录  | 30–120 分钟 |
| 管理层评审（MRM）     | 管理决策记录，自动提炼行动项 | 60–120 分钟 |
| 跨部门协调会         | 多人讨论，需说话人分离    | 30–60 分钟  |

---

## 2　系统总体架构

### 2.1　架构概述

系统采用三层架构设计：输入层、处理管道层、输出层，全程在本地 CPU 环境中完成音频转写工作。V1.1 在处理管道层引入双模型可选策略，进一步提升会议场景识别质量。

### 2.2　数据流架构图

```
┌───────────────────────────────────────────────────────────────────────┐
│                本地会议录音识别系统（纯 CPU 部署  V1.1）                 │
├───────────────┬───────────────────────────────┬───────────────────────┤
│    输入层      │         处理管道层              │        输出层          │
│               │                               │                       │
│  .mp3 / .wav  │  Step 1  FSMN-VAD             │  ✓ 带时间戳文本        │
│  .m4a / .aac  │          语音端点检测           │  ✓ 说话人标注          │
│  .flac        │              ↓                │  ✓ 标点恢复文本        │
│  实时麦克风    │  Step 2  ASR 核心（双选）       │  ✓ 数字/单位规范化     │
│  Teams 录制   │  ★ Fun-ASR-Nano（质量优先）    │  ✓ Word 文档导出       │
│  会议录音机   │    Paraformer-large（吞吐优先） │  ✓ JSON 结构化输出     │
│               │              ↓                │  ✓ LLM 摘要（可选）   │
│               │  Step 3  CAM++ 说话人分离      │                       │
│               │  Step 4  CT-Transformer 标点   │                       │
│               │  Step 5  FST-ITN 规范化        │                       │
├───────────────┴───────────────────────────────┴───────────────────────┤
│         全程本地运行  ·  ONNX Runtime 推理  ·  数据不出设备              │
└───────────────────────────────────────────────────────────────────────┘
```

### 2.3　核心技术栈

| 组件     | 技术选型                | 版本要求     | 说明                  |
| ------ | ------------------- | -------- | ------------------- |
| 语音识别框架 | FunASR (ModelScope) | ≥ 1.0    | 阿里达摩院开源，工业级品质       |
| 推理引擎   | ONNX Runtime        | ≥ 1.16   | CPU 推理加速，支持 INT8 量化 |
| 说话人分离  | CAM++               | 最新版      | 会议多说话人识别与标注         |
| 本地 LLM | Qwen2.5 + Ollama    | 7B / 14B | 可选：本地生成会议摘要         |
| 运行语言   | Python              | 3.10     | 推荐 Conda 虚拟环境管理     |
| 容器化    | Docker              | ≥ 20.10  | 生产部署，环境一致性保证        |
| 音频处理   | FFmpeg              | ≥ 6.0    | 格式转换，重采样至 16kHz     |

---

## 3　模型组件设计　【V1.1 重点更新】

### 3.1　【V1.1 新增】ASR 核心模型横向对比

V1.1 新增三款主流 FunASR 模型的横向对比，用于指导模型选型决策。其中 Fun-ASR-Nano-2512 为官方 2025 年最新发布，针对会议室远场与工业噪声场景专项优化，是 CREMER Wuxi 会议录音场景的**首选推荐**。

| 模型                               | 参数规模  | 训练数据规模      | 中英混合        | 远场噪声优化          | CPU 推理速度   | 推荐场景                        |
| -------------------------------- | ----- | ----------- | ----------- | --------------- | ---------- | --------------------------- |
| ⭐ **Fun-ASR-Nano-2512**（V1.1 首选） | ~800M | 数千万小时真实工业数据 | ✅ 极强，支持31语言 | ✅ 专项优化，准确率 93%+ | 中等（质量优先）   | 质量例会 / CAPA 评审 / MRM / 审核记录 |
| Paraformer-large ONNX INT8       | ~220M | 6万小时标准中文    | ✅ 强         | 一般              | 高（~78× 实时） | 批量离线转写 / 归档                 |
| SenseVoiceSmall                  | ~330M | 40万小时多语言    | ✅ 强         | 一般              | 高          | 含情感识别 / 多语言快速场景             |

> 注：⭐ 首选推荐模型为 Fun-ASR-Nano-2512。

### 3.2　【V1.1 新增】双模型部署策略

结合 CREMER Wuxi 质量部的实际场景，V1.1 推荐采用"双模型灵活切换"策略：

| 使用场景                 | 推荐模型                    | 优先级   | 原因                   |
| -------------------- | ----------------------- | ----- | -------------------- |
| 质量例会 / CAPA 评审 / MRM | Fun-ASR-Nano-2512       | 准确率优先 | 远场拾音、多人发言、中英混合频繁     |
| 内外部审核记录（边走边讲）        | Fun-ASR-Nano-2512       | 准确率优先 | 现场噪音多，声学条件复杂         |
| 历史会议批量归档处理           | Paraformer-large INT8   | 速度优先  | 大量文件，快速处理比精度更重要      |
| 培训录制（近场标准普通话）        | Paraformer-large INT8   | 速度优先  | 录音条件好，Paraformer 已足够 |
| 实时流式听写（未来扩展）         | paraformer-zh-streaming | 延迟优先  | 专用流式模型，低延迟           |

### 3.3　其他组件选型总览

| 模块       | 模型名称      | 推理格式    | CPU 推理速度     | 功能说明                            |
| -------- | --------- | ------- | ------------ | ------------------------------- |
| VAD 语音检测 | fsmn-vad  | ONNX    | 极快 (< 1× 实时) | 检测语音/静音边界，过滤无效片段                |
| 说话人分离    | cam++     | PyTorch | 中等           | 区分会议中不同说话人，输出 SPEAKER_0/1/2…    |
| 标点恢复     | ct-punc-c | ONNX    | 快            | 为识别文本自动添加句号、逗号、问号等标点            |
| 数字规范化    | fst-itn   | FST     | 极快           | "三百元" → "300元"，"百分之九十五" → "95%" |

### 3.4　INT8 量化性能对比（Paraformer-large 高吞吐模式）

对 Paraformer-large 模型进行 ONNX INT8 静态量化，可在不显著损失精度（CER 增加 < 0.5%）的前提下大幅提升速度。Fun-ASR-Nano 暂不支持 INT8 量化，以模型原始精度推理。

| 配置方案          | RTF（实时率↓） | 速度比（↑） | 内存占用    | 备注             |
| ------------- | --------- | ------ | ------- | -------------- |
| FP32 单线程（未优化） | 0.0976    | ~10×   | 880 MB  | 基准，不推荐生产使用     |
| INT8 单线程      | 0.0484    | ~20×   | 220 MB  | 量化后推理速度提升约 2 倍 |
| INT8 × 8 线程   | ~0.015    | ~65×   | ~500 MB | 推荐：8核机器日常批量使用  |
| INT8 × 16 线程  | 0.0127    | ~78×   | ~800 MB | 推荐：批量处理场景      |
| INT8 × 32 线程  | 0.0031    | ~319×  | ~1.5 GB | 高性能服务器，极致吞吐    |

> 注：RTF = 处理时间 / 音频时长；RTF=0.01 意味着 1 小时录音约 36 秒完成转写。

---

## 4　详细处理流程

### 4.1　离线批处理流程

- **▶ Step 1　音频输入**：接收 .mp3 / .wav / .m4a / .flac 等格式录音文件
- **▶ Step 2　格式预处理**：FFmpeg 统一转换为 16kHz 单声道 WAV（PCM 16-bit），确保模型输入规格一致
- **▶ Step 3　VAD 端点检测**：FSMN-VAD 检测语音活动区间，剔除静音片段，输出有效语音时间戳列表
- **▶ Step 4　ASR 核心识别**：根据场景选择 Fun-ASR-Nano（质量优先）或 Paraformer-large INT8（吞吐优先）
- **▶ Step 5　说话人分离**：CAM++ 对全段音频进行声学嵌入，聚类后标注每段文本对应的说话人 ID
- **▶ Step 6　标点恢复**：CT-Transformer 为识别文本自动填充标点符号，提升可读性
- **▶ Step 7　ITN 规范化**：FST-ITN 将口语化数字/单位转为书面格式（"百分之九十五" → "95%"）
- **▶ Step 8　热词后处理**：基于热词表对低置信度词进行上下文替换，提升专业术语准确率
- **▶ Step 9　结果输出**：生成带时间戳、说话人标注的结构化文本，导出为 TXT / Word / JSON

### 4.2　关键参数配置说明

| 参数名称               | 推荐值                | 说明                                      |
| ------------------ | ------------------ | --------------------------------------- |
| ncpu               | 总核心数 / 并发进程数       | 控制每个 AutoModel 实例使用的 CPU 核心数，多进程时避免资源争抢 |
| batch_size_s       | 200–300            | 每批处理的音频秒数，值越大吞吐越高，内存占用相应增加              |
| merge_length_s     | 15                 | VAD 合并长度上限（秒），减少短句碎片，提升标点质量             |
| decoder-thread-num | CPU 核心数 / 2        | WebSocket 服务模式下解码并行线程数                  |
| quantize           | true（仅 Paraformer） | 启用 INT8 动态量化，推理速度提升约 2 倍，精度损失 < 0.5%    |
| fallback-num       | 20                 | 保留 20 个精度敏感层为 FP32，平衡速度与准确率             |
| merge_vad          | true               | 合并 VAD 分段，减少因短停顿导致的断句碎片                 |
| language           | "auto"             | 自动检测中英文，无需手动指定，适合混合发言场景                 |

---

## 5　热词定制方案

### 5.1　热词方案说明

质量管理会议中大量使用缩写与专业术语，通用 ASR 模型对这类低频词识别准确率偏低。FunASR（包括 Fun-ASR-Nano）支持通过热词表进行上下文偏置（Contextual Biasing），在不重新训练模型的前提下，将目标词的识别权重提升，可将专业术语识别准确率提升 30–50%。

### 5.2　热词分类建议

| 类别      | 热词示例                                            | 权重建议 | 说明        |
| ------- | ----------------------------------------------- | ---- | --------- |
| 质量管理术语  | CAPA, WCM, RFT, MOC, SOP, GMP, OOS, OOT, CCP    | 20   | 核心术语，权重最高 |
| 生产工艺术语  | 量杯升降, 灌装, 裂缝检测, 封口强度, 转速                        | 15   | 设备与工艺相关词汇 |
| 项目/系统名称 | CREMER, Q-Touch, PCS, SAP, MES, SCADA           | 20   | 系统与项目名称   |
| 产品名称    | XXL Pouch, 留香珠, JP 855ml, 洗衣凝珠                  | 15   | 产品型号名称    |
| 组织/人员   | 质量部, 生产部, Owen, Jason, Tom                      | 10   | 部门与人员姓名   |
| 英文专业词   | Audit, Non-conformance, Deviation, Batch record | 15   | 审核与记录术语   |

### 5.3　热词文件格式示例

```
# hotwords.txt — CREMER Wuxi Quality Dept
CAPA 20
WCM 20
RFT 20
MOC 15
SOP 15
GMP 15
量杯升降 15
裂缝检测 15
封口强度 15
XXL Pouch 15
Q-Touch 20
Non-conformance 15
```

---

## 6　硬件配置建议

### 6.1　配置方案对比

| 配置方案  | CPU            | 内存    | 推荐模型                                     | 转录速度              | 适用场景     |
| ----- | -------------- | ----- | ---------------------------------------- | ----------------- | -------- |
| 基础配置  | 4 核 / Intel i5 | 8 GB  | Paraformer-small INT8                    | 约 15× 实时          | 偶发单次会议转写 |
| 推荐配置  | 8 核 / Intel i7 | 16 GB | Fun-ASR-Nano（主）/ Paraformer INT8（批量）     | 主：约 8× / 批量：约 50× | 日常质量会议场景 |
| 高性能配置 | 16 核 / Xeon    | 32 GB | Fun-ASR-Nano + 多进程 or Paraformer INT8×32 | 约 150× 实时         | 批量离线处理   |

### 6.2　存储空间需求

| 组件                         | 占用空间          | 备注                                 |
| -------------------------- | ------------- | ---------------------------------- |
| Fun-ASR-Nano-2512          | ~1.6 GB       | 首选 ASR 模型，V1.1 新增                  |
| Paraformer-large ONNX INT8 | ~220 MB       | 量化后备用模型                            |
| fsmn-vad ONNX              | ~30 MB        | 语音端点检测模型                           |
| ct-punc-c ONNX             | ~85 MB        | 标点恢复模型                             |
| cam++ 说话人模型                | ~70 MB        | 说话人分离模型                            |
| fst-itn 语言模型               | ~250 MB       | ITN 数字规范化                          |
| Python 环境及依赖               | ~3–4 GB       | conda 虚拟环境，含 PyTorch CPU 版         |
| 录音文件（参考）                   | ~50–200 MB/小时 | MP3 128kbps ≈ 56MB/h；WAV ≈ 345MB/h |

### 6.3　操作系统兼容性

| 操作系统                  | 支持状态   | 说明                   |
| --------------------- | ------ | -------------------- |
| Windows 10 / 11 (x64) | ✅ 完全支持 | 推荐日常桌面办公部署           |
| Ubuntu 20.04 / 22.04  | ✅ 最佳支持 | 生产服务器推荐，Docker 支持最完善 |
| macOS (Intel / M 系列)  | ✅ 支持   | M 系列芯片可额外启用 MPS 加速   |
| Windows Server 2019+  | ✅ 支持   | 企业服务器部署，建议 Docker 运行 |

---

## 7　部署方案　【V1.1 代码更新】

### 7.1　方案一：Python 直接部署（推荐入门）

以下代码已更新为 V1.1 首选模型 Fun-ASR-Nano-2512，`hub="ms"` 使用 ModelScope 国内源加速下载：

# Step 1: 创建 conda 虚拟环境

conda create -n meeting-asr python=3.10

conda activate meeting-asr

# Step 2: 安装 CPU 版 PyTorch

pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

# Step 3: 安装 FunASR

pip install funasr onnxruntime ffmpeg-python

# Step 4: 运行识别 —— Fun-ASR-Nano（V1.1 首选）

from funasr import AutoModel

from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(

    model='FunAudioLLM/Fun-ASR-Nano-2512',  # ★ V1.1 首选模型

    vad_model='fsmn-vad',

    punc_model='ct-punc',

    spk_model='cam++',        # 说话人分离

    device='cpu',

    ncpu=8,                   # 按实际 CPU 核心数调整

    hub='ms',                 # 使用 ModelScope 国内源

)

res = model.generate(

    input='meeting.mp3',

    language='auto',          # 自动识别中英文

    use_itn=True,             # 数字规范化

    merge_vad=True,           # 合并 VAD 分段

    hotword='hotwords.txt',   # 质量术语热词

)

for seg in res:

    spk  = seg.get('spk', 'SPK_?')

    text = rich_transcription_postprocess(seg['text'])

    t0   = seg['timestamp'][0][0] / 1000

    t1   = seg['timestamp'][-1][1] / 1000

    print(f'[{t0:.1f}s-{t1:.1f}s] [{spk}] {text}')

# --- 切换为高吞吐模式（批量归档）---

# model = AutoModel(

# model='paraformer-zh',  # 高吞吐备用模型

# vad_model='fsmn-vad',

# punc_model='ct-punc-c',

# spk_model='cam++',

# device='cpu', ncpu=8, hub='ms',

# )

### 7.2　方案二：Docker 容器化部署（推荐生产）

# Step 1: 拉取官方 CPU 镜像（使用阿里云源加速）

docker pull registry.cn-hangzhou.aliyuncs.com/funasr_repo/funasr:funasr-runtime-sdk-cpu-0.4.1

# Step 2: 启动容器

mkdir -p ./funasr-resources/models

docker run -itd --name funasr-cpu </span>

  -p 10095:10095 </span>

  -v $PWD/funasr-resources:/workspace/resources </span>

  registry.cn-hangzhou.aliyuncs.com/funasr_repo/funasr:funasr-runtime-sdk-cpu-0.4.1

# Step 3: 启动离线转写服务

docker exec -it funasr-cpu bash

cd /workspace/FunASR/runtime

nohup bash run_server.sh </span>

  --download-model-dir /workspace/resources/models </span>

  --model-dir damo/speech_paraformer-large-vad-punc_asr_nat-zh-cn-16k-common-vocab8404-onnx </span>

  --vad-dir damo/speech_fsmn_vad_zh-cn-16k-common-onnx </span>

  --punc-dir damo/punc_ct-transformer_cn-en-common-vocab471067-large-onnx </span>

  --decoder-thread-num 4 --io-thread-num 2 </span>

  --hotword /workspace/resources/hotwords.txt > server.log 2>&1 &

### 7.3　方案三：本地 RESTful API 服务

from fastapi import FastAPI, UploadFile, File

from funasr import AutoModel

import tempfile, os

app   = FastAPI(title='会议录音识别服务 V1.1')

# V1.1: 默认加载 Fun-ASR-Nano

model = AutoModel(model='FunAudioLLM/Fun-ASR-Nano-2512',

                  vad_model='fsmn-vad', punc_model='ct-punc',

                  spk_model='cam++', device='cpu', ncpu=8, hub='ms')

@app.post('/transcribe')

async def transcribe(file: UploadFile = File(...)):

    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:

        tmp.write(await file.read())

        tmp_path = tmp.name

    res = model.generate(input=tmp_path, language='auto',

                         use_itn=True, merge_vad=True)

    os.unlink(tmp_path)

    return {'segments': res}

# 启动命令: uvicorn app:app --host 0.0.0.0 --port 8000

---

## 8　输出格式设计

### 8.1　标准输出字段

| 字段名             | 类型     | 说明              | 示例值            |
| --------------- | ------ | --------------- | -------------- |
| timestamp_start | float  | 片段开始时间（秒）       | 12.3           |
| timestamp_end   | float  | 片段结束时间（秒）       | 18.7           |
| speaker_id      | string | 说话人编号（CAM++ 输出） | SPEAKER_02     |
| text            | string | 识别文本（含标点）       | 本次CAPA已完成根因分析。 |
| confidence      | float  | 识别置信度（0–1）      | 0.93           |
| language        | string | 检测到的语言          | zh             |

### 8.2　输出示例

**① JSON 结构化输出：**

[

  {

    "timestamp_start": 12.3,

    "timestamp_end":   18.7,

    "speaker_id":      "SPEAKER_01",

    "text":            "本次CAPA已完成根因分析，建议下周提交关闭报告。",

    "confidence":      0.93

  },

  {

    "timestamp_start": 19.1,

    "timestamp_end":   24.5,

    "speaker_id":      "SPEAKER_02",

    "text":            "OK, I will follow up with Jason on the RFT data.",

    "confidence":      0.91

  }

]

**② 纯文本输出（带时间戳）：**

```
[00:12.3 - 00:18.7]  [SPEAKER_01]  本次CAPA已完成根因分析，建议下周提交关闭报告。
[00:19.1 - 00:24.5]  [SPEAKER_02]  OK, I will follow up with Jason on the RFT data.
[00:25.0 - 00:31.2]  [SPEAKER_01]  好的，请记录在行动项跟踪表里，负责人Jason，截止5月1号。
```

### 8.3　导出格式支持

| 格式           | 适用场景        | 包含信息           |
| ------------ | ----------- | -------------- |
| .txt（带时间戳）   | 快速查阅、存档     | 时间戳 + 说话人 + 文本 |
| .docx（Word）  | 正式会议纪要      | 格式化文本、表格、标题    |
| .json（结构化）   | API 集成、数据分析 | 全字段结构化数据       |
| .xlsx（Excel） | 行动项跟踪表      | 说话人、文本、时间，支持筛选 |
| .srt（字幕）     | 录像字幕叠加      | 字幕格式，与视频同步     |

---

## 9　可选扩展——LLM 本地会议摘要

### 9.1　扩展架构

```
  FunASR 转写结果（带说话人标注）
            │
            ▼
  ┌─────────────────────┐
  │   Prompt 模板填充    │
  │  （会议场景 + 文本）  │
  └──────────┬──────────┘
             │
             ▼
  ┌─────────────────────┐
  │  Ollama + Qwen2.5   │   本地运行，无网络请求
  │  （7B / 14B 模型）   │
  └──────────┬──────────┘
             │
             ▼
  ✓ 会议主题摘要     ✓ 关键决策列表
  ✓ 行动项（含责任人 + 截止日期）
  ✓ 风险提示         ✓ 下次会议议题
```

### 9.2　Prompt 模板示例（质量会议场景）

```
你是一位专业的质量管理会议助手。
请根据以下会议转写记录生成结构化会议纪要，输出格式如下：

【会议主题】：
【参会人员】：
【关键决策】：
  1. ...
  2. ...
【行动项跟踪】：
  | 序号 | 行动项内容 | 责任人 | 截止日期 | 优先级 |
  |------|-----------|--------|---------|-------|
【风险提示】：
【下次会议议题建议】：

会议转写内容如下：
{transcript}
```

---

## 10　实施路线图　【V1.1 更新】

| 阶段                | 时间     | 主要任务                                                                                                                 | 交付物                                        |
| ----------------- | ------ | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| 第一阶段 环境搭建         | Week 1 | • 安装 Conda / Python 3.10<br>• 安装 FunASR + ONNX Runtime<br>• 模型下载（Fun-ASR-Nano + Paraformer）<br>• 完成中文会议录音基础识别测试      | 可运行的基础 ASR 脚本<br>识别效果验证报告                  |
| 第二阶段 模型优化【V1.1更新】 | Week 2 | • **Fun-ASR-Nano vs Paraformer-large 对比测试**<br>• 选定各场景主模型（质量/批量）<br>• 配置说话人分离（CAM++）<br>• 建立质量术语热词库 v1.0<br>• 性能基准测试 | 模型选型决策报告<br>优化后双模型管道<br>热词库 v1.0<br>性能基准报告 |
| 第三阶段 工程化          | Week 3 | • Docker 化封装部署<br>• 开发 FastAPI RESTful 接口<br>• 设计结构化输出模板<br>• Word / Excel 导出功能开发                                    | Docker 镜像<br>API 接口文档<br>输出模板文件            |
| 第四阶段 集成扩展         | Week 4 | • 部署 Ollama + Qwen2.5<br>• 开发 LLM 摘要生成模块<br>• （可选）Teams/SharePoint 集成<br>• 用户培训与使用文档                                 | 完整会议摘要功能<br>用户操作手册<br>系统上线                 |

---

## 11　风险与应对

| 风险点                              | 影响等级 | 应对措施                                                                 |
| -------------------------------- | ---- | -------------------------------------------------------------------- |
| 方言 / 口音识别率低                      | 中    | • Fun-ASR-Nano 覆盖 7 大方言、26 种地区口音<br>• 配置地域口音对应热词<br>• 录音时尽量使用标准普通话   |
| 多人同时说话（串音）                       | 高    | • 会前制定发言规范（一人一次）<br>• 调整 CAM++ 聚类敏感度参数<br>• 后期人工校对关键片段               |
| 长会议（> 2 小时）内存溢出                  | 中    | • 按时间分段处理（每段 ≤ 30 分钟）<br>• 调小 batch_size_s 参数<br>• 监控内存占用，设置上限告警     |
| Fun-ASR-Nano CPU 速度慢于 Paraformer | 中    | • 高准确率场景使用 Fun-ASR-Nano<br>• 批量归档切换 Paraformer INT8<br>• 双模型策略已覆盖此风险 |
| 背景噪音干扰识别                         | 中    | • Fun-ASR-Nano 专项远场噪声优化<br>• 会议室使用定向麦克风<br>• FSMN-VAD 过滤低信噪比片段       |
| 专业新术语未覆盖                         | 低    | • 定期更新热词库（建议每季度）<br>• 收集识别错误案例，持续优化<br>• 考虑领域微调（需标注数据）               |
| 模型下载依赖 ModelScope                | 中    | • hub="ms" 使用国内源加速<br>• 预先下载并本地缓存所有模型文件<br>• 使用 Docker 镜像打包模型        |

---

> 📌 **V1.1 更新说明**：本版本在 V1.0 基础上，引入 Fun-ASR-Nano-2512 作为首选 ASR 核心模型，新增双模型部署策略（质量优先 vs 吞吐优先），更新部署代码示例（含 `hub="ms"` 国内加速），新增 Week2 Fun-ASR-Nano 对比测试任务。原有架构逻辑、接口设计、热词方案保持不变。

---


