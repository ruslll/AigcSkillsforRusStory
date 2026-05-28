# 《降噪》— AI 短剧广告 PRD

> 蓝牙耳机 × 职场爽剧 × Wan2.1 I2V 全流程
> 5 集 × 2-3 分钟，抖音/B站/视频号分发

---

## 一、项目概述

### 1.1 产品定位

将蓝牙耳机植入 5 集职场爽剧，耳机不是被推销的产品，而是剧情核心道具——**降噪 = 过滤谎言，听见真相**。

### 1.2 商业目标

| 指标 | 目标 |
|------|------|
| 完播率 | >60%（爽剧节奏保证） |
| 产品记忆度 | 观众自发关联"降噪 = 听见真实" |
| 单集成本 | <500 元（AI 生成为主 + 少量实拍补位） |
| 总周期 | 4 周（从剧本到发布） |

### 1.3 核心卖点

- **不是广告，是短剧** — 产品功能就是超能力
- **爽剧逻辑保证传播** — 每集有打脸名场面 + 悬念钩子
- **AI 生成降本** — 环境/产品/特效由 AI 出，真人只拍核心表演

---

## 二、门控机制（Gating）

### Gate 0：剧本审核 ⏳
- [ ] 5 集完整分镜脚本完成
- [ ] 编剧 agent 自审 + Claude 二审
- [ ] 每集爽点/打脸/钩子检查通过
- [ ] 产品露出方式审核（不硬植入）
- **出口**：完整分镜脚本 × 5 集

### Gate 1：视觉概念验证
- [ ] 每集关键帧 base image 生成（SDXL，3-5 张/集）
- [ ] 人设视觉一致性方案确定（FaceID/固定 prompt 模板）
- [ ] 色调影调方案锁定（冷灰→暖金渐变）
- **出口**：关键帧图集 + 视觉方案文档

### Gate 2：I2V 镜头生成
- [ ] 所有 AI 可生成镜头完成（环境/产品/特效/背影）
- [ ] 镜头质量抽检（无噪声、运动自然、面部可接受）
- [ ] 失败镜头重拍清单
- **出口**：全部 AI 镜头素材库

### Gate 3：后期组装
- [ ] 实拍镜头 + AI 镜头拼接
- [ ] 声音设计（双层音轨——"听见真相"的效果）
- [ ] 字幕 + 特效合成
- [ ] BGM + 音效
- **出口**：5 集成片（粗剪）

### Gate 4：终审发布
- [ ] 全片审核（剧情连贯、爽点到位、产品露出自然）
- [ ] 多平台格式适配（9:16 竖屏 + 16:9 横屏）
- [ ] 标题/封面/文案
- **出口**：发布版 × 3 平台

---

## 三、技术 SOP

### 3.1 Base Image 生成

```
工具：ComfyUI + RealVisXL v5
分辨率：832×480 (横屏)
参数：steps=25, cfg=7.5, sampler=euler, scheduler=normal

Prompt 模板（人像）：
"East Asian Chinese [gender], [age] years old, [expression], [action],
[clothing style], [lighting], [camera angle], photorealistic, 4K"

Prompt 模板（环境）：
"[scene description], [time of day], [lighting quality],
[atmosphere], [camera angle], photorealistic, 4K"
```

### 3.2 I2V 视频生成

```
模型：wan2.1-i2v-14b-480p-Q8_0.gguf
节点：UnetLoaderGGUF → CLIPLoader(type=wan) → WanImageToVideo → KSampler
参数：
  - 人物镜头：steps=12, cfg=5.5, "micro-movements only"
  - 环境镜头：steps=20, cfg=7.0, "slow cinematic push-in"
  - 产品特写：steps=15, cfg=6.5, "smooth slow motion"
  - 固定：L=81, 832×480, sampler=euler, scheduler=simple, shift=8.0
  - Per-sample ComfyUI restart（V100 VRAM 碎片化对策）
```

### 3.3 声音设计（核心差异化）

双层音轨实现方案：
```
Layer 1（表面声音）：正常对话，高频清晰
Layer 2（真相频率）：<20Hz 低频震动，仅在角色戴耳机时出现

ffmpeg 实现：
[1:a]highpass=f=200,volume=1.0[surface];
[2:a]lowpass=f=60,volume=0.4,aecho=0.8:0.7:20:0.5[truth];
[surface][truth]amix=inputs=2[aout]
```

### 3.4 后期组装

```
工具：ffmpeg + Python 脚本
格式：720×1280 (9:16 竖屏)
转场：crossfade 0.7s
字幕：NotoSansCJK-Bold (中文), drawtext 动画
BGM：ffmpeg 合成 ambient pad（按情绪切 mood）
品牌露出：片尾 3s 金色 CTA 卡
```

---

## 四、检核清单（Checklist）

### 每集成品检核

| # | 检查项 | 标准 | 通过 |
|---|--------|------|------|
| 1 | 片头 hook | 3s 内建立悬念/冲突 | |
| 2 | 爽点到位 | 观众有"爽"的情绪峰值 | |
| 3 | 产品露出自然 | 角色使用产品，不是展示产品 | |
| 4 | 片尾钩子 | 清晰悬念，引人点下一集 | |
| 5 | 人物一致性 | 同角色跨镜头面部接近 | |
| 6 | 声音设计 | 双层音轨可感知 | |
| 7 | 字幕可读 | 字体大小/颜色/对比度合适 | |
| 8 | 时长 | 2-3 分钟 | |
| 9 | 文件规格 | 720×1280, h264, AAC 128kbps | |

### 全系列检核

| # | 检查项 | 标准 | 通过 |
|---|--------|------|------|
| 1 | 剧情连贯 | 5 集故事线无断裂 | |
| 2 | 情绪曲线 | 有起有伏，Ep5 封神 | |
| 3 | 产品价值传递 | 看完知道耳机"降噪=听见真相" | |
| 4 | 可发布性 | 无版权/合规问题 | |

---

## 五、里程碑与排期

| 周 | Gate | 产出 | 关键依赖 |
|----|------|------|---------|
| W1 | G0→G1 | 剧本定稿 + 关键帧 | 编剧 agent 产出 |
| W2 | G2 | 全部 AI 镜头 | GPU 批量（V100 × 4） |
| W3 | G3 | 粗剪成片 | 声音设计开发 |
| W4 | G4 | 发布版 | 多平台适配 |

---

## 六、风险与对策

| 风险 | 概率 | 影响 | 对策 |
|------|------|------|------|
| 人物面部一致性差 | 高 | 中 | FaceID + 固定 seed + 同一 base image 模板 |
| 物理交互失真 | 高 | 低 | 避免接触性动作，用状态变化替代 |
| GPU 生成时间超预期 | 中 | 高 | 提前预估、并行多 GPU、per-sample 重启 |
| 爽剧节奏难以 AI 实现 | 中 | 中 | 关键表演镜头真人补拍 |
| 声音设计过于复杂 | 低 | 中 | 先做简化版，逐步迭代 |

---

## 七、团队与角色

| 角色 | 负责 | 工具/Agent |
|------|------|-----------|
| 编剧 | 5 集分镜脚本 | scriptwriter skill |
| 视觉导演 | base image + I2V | ComfyUI + Wan2.1 + wan2.1-aigc-expert |
| 后期导演 | 组装 + 声音 + 字幕 | ffmpeg + wan-comfyui-recipes |
| 制片 | 进度管理 + 检核 | Claude Code + TodoWrite + Cron |
| 审核 | Gate 把关 | Claude 二审 |

---

*PRD 版本：v1.0 | 创建：2026-05-28 | 状态：Gate 0 — 剧本待完整输出*
