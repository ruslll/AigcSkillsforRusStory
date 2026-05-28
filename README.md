# AIGC 团队技能栈 — Team Skill Stack

> 咸鱼广告片 + 降噪爽剧 双项目实战验证
> 6 个 Skill，覆盖创意→技术→制片→后制→调度 全链路
> 备份日期：2026-05-28

---

## 全链路覆盖

```
创意/编剧          技术基座          制片指导          后期制作          GPU 调度        项目管理
scriptwriter  →  wan2.1-expert  →  wan-recipes  →  aigc-post  →  aigc-batch  →  aigc-producer
   (编剧)         (硬件/模型)        (场景/参数)       (ffmpeg)       (批量渲染)        (门控/检核)
```

---

## Skill 清单

### 1. wan2.1-aigc-expert — 技术基座

**角色**：AIGC 技术专家
**知识范围**：GPU 硬件（V100）× Wan2.1 架构（DiT/Flow Matching）× ComfyUI 环境

**关键决策**：
- V100 只能用 GGUF Q8_0，fp8 safetensors 输出噪声
- PyTorch 2.5.1+cu121（唯一兼容 SM70 的版本）
- Flash Attention 不可用（需 SM80+）
- per-sample ComfyUI 重启（VRAM 碎片化对策）

**文件**：SKILL.md（含硬件、架构、节点、排查、调试命令）

---

### 2. wan-comfyui-recipes — 制片指导

**角色**：场景编排方法论
**知识范围**：节点链 × 参数标定表 × 翻车实录 × Prompt 工程

**已验证场景（5 个，xianyu 实战）**：
| 场景 | 产品 | 核心参数 |
|------|------|---------|
| 电商产品展示 | s1 香水 | steps=15, cfg=6.5 |
| 餐饮美食视频 | s2 火锅 | steps=15, cfg=6.0 |
| 空镜素材生成 | s3 赛博朋克 | steps=20, cfg=7.0 |
| 老照片复活 | s4 复古照 | steps=12, cfg=5.5 |
| 房产室内漫游 | s5 客厅 | steps=20, cfg=7.0 |

**翻车实录**：
- fp8 → 噪声（V100 无原生 fp8）
- VRAM 碎片化 → 二次生成卡死
- LoadImage 不识别 → 需要 API 上传
- uni_pc sampler → flow matching 不兼容
- 物理接触动作 → 失真（无物理引擎）
- 中文 prompt → 远不如英文稳定
- ffmpeg filter_complex split → 必须显式 split

**文件**：SKILL.md + docs/（能力矩阵、排错树、训练指南）+ scenarios/（15 个场景目录）

---

### 3. scriptwriter — 编剧

**角色**：短剧广告编剧 Agent
**方法**：Seedance 2.0 三层结构 → L1 叙事约束 × L2 素材关系 × L3 场景模板

**已验证产出**：
- 《同一首歌》— 蓝牙耳机 55s，地铁偶遇
- 《杯底的字》— 保温杯 50s，父爱沉默
- 《手知道》— 护手霜 48s，母亲的双手
- 《降噪》— 蓝牙耳机爽剧 5 集 152 镜 8 分 13 秒

**5 类场景模板**：深夜守候 / 味道记忆 / 不起眼的守护 / 意外连接 / 自我重启

**文件**：SKILL.md

---

### 4. aigc-post — 后期制作工具

**角色**：统一后制管线
**功能**：
- 竖屏 9:16 转换（blur fill，720×1280）
- 定格帧扩展（短视频适配长配音）
- 字幕动画（标题 slide-down + 定价金条 + 片尾 CTA）
- BGM 合成（ffmpeg pink noise ambient pad，4 种 mood）
- 多镜 crossfade（xfade=fade, 0.7s）
- 片头片尾卡（color + drawtext）
- Master Reel（多场景合一总展示片）

**关键坑**：
- split filter 必须显式调用
- 不用 -shortest（被音频提前截断），只用 -t
- filter_complex 用 script 文件避免转义地狱

**文件**：SKILL.md

---

### 5. aigc-batch — GPU 批量调度

**角色**：标准化 I2V 批量生成
**能力**：
- per-sample ComfyUI 重启（V100 必须）
- 配置驱动（JSON shot_spec）
- 进度监控（队列 + KSampler + GPU）
- 质量检查（噪声检测、文件大小）
- 失败重试（VRAM 碎片 → 重启重试）
- 多 GPU 并行（CUDA_VISIBLE_DEVICES + 独立 database）
- 时间估算（12/15/20 steps → 18/23/30 min）

**文件**：SKILL.md

---

### 6. aigc-producer — 项目管理

**角色**：AIGC 制片人
**能力**：
- 5 级门控模型（G0 剧本 → G1 视觉 → G2 视频 → G3 后期 → G4 发布）
- 每关 checklist + 出站条件
- 标准目录结构模板
- Agent 调度（什么时候调 scriptwriter / aigc-batch / aigc-post）
- 进度追踪（TodoWrite + Cron）

**文件**：SKILL.md

---

## 生产管线（端到端）

```
G0: scriptwriter 出分镜
  ↓
G1: SDXL base image（ComfyUI + RealVisXL v5）
  ↓
G2: Wan2.1 I2V 批量生成（aigc-batch + wan2.1-aigc-expert）
  ↓
G3: ffmpeg 后制组装（aigc-post）
  ↓
G4: 终审发布（aigc-producer 检核）
```

## 基础设施

| 资源 | 配置 | 用途 |
|------|------|------|
| GPU 服务器 | 4× V100 32GB, 122.226.67.122:40022 | I2V 批量生成 |
| 本地工作站 | Surface Pro 5, Ubuntu 24.04 | 后期制作 + 项目管理 |
| ComfyUI | v0.19.3, Python 3.11, PyTorch 2.5.1+cu121 | 视频生成引擎 |
| SDXL | RealVisXL v5, 832×480 | Base image 生成 |
| Wan2.1 I2V | GGUF Q8_0 14B, L=81, 16fps | 图生视频 |
| edge-tts | zh-CN-XiaoxiaoNeural, rate=-10% | 配音生成 |
| ffmpeg | 6.1.1 | 视频后制 |

## 已验证指标

| 指标 | 值 |
|------|-----|
| 单镜 I2V 时间 | 12-30 min（12-20 steps） |
| 5 场景 20 镜批量 | ~7 hours（单 GPU） |
| Base image 生成 | ~30s/image（SDXL） |
| 配音生成 | ~10s/条（edge-tts） |
| 视频组装 | ~15s/场景（ffmpeg） |
| 成品格式 | 720×1280 竖屏, h264 CRF20, AAC 128kbps |
| 单场景文件 | 2-6MB（4 镜 crossfade, 30s） |

## 已知限制

| 限制 | 影响 | 应对 |
|------|------|------|
| V100 无 fp8 原生计算 | fp8 模型不可用 | GGUF Q8_0 only |
| VRAM 碎片化 | 连续生成失败 | per-sample 重启 |
| 无物理引擎 | 物体交互失真 | 用状态变化替代接触动作 |
| 中文 prompt 差 | 场景理解弱 | 英文 prompt + ethnicity 限定 |
| 人脸一致性差 | 跨镜头人物不同 | FaceID（待部署）/ 背影/局部替代 |
| 无法生成文字 | 屏幕/招牌乱码 | 后期合成 |
| V100 不支持 Flash Attn | 注意力计算慢 | 接受 87s/step |
