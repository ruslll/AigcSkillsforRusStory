# LoRA / ControlNet 训练指南

## 为什么需要训练

Wan 2.1 的基座模型是通用视频生成，但特定场景（你的人物/你的画风/你的产品）需要定制化。训练 LoRA 是性价比最高的定制方式。

## 训练工具选择

| 工具 | 适用场景 | 难度 | 推荐 |
|------|---------|------|------|
| Kohya SS | Wan LoRA 训练 | ⭐⭐ | 最成熟 |
| AI-Toolkit | ControlNet 训练 | ⭐⭐⭐ | 进阶 |
| Diffusers | 全自定义 | ⭐⭐⭐⭐ | 研发场景 |

## LoRA 训练规范

### 人物 ID LoRA

**数据要求**
- 数量: 20-50 张同一人正脸/半身照
- 分辨率: 512×512 以上
- 多样性: 不同角度、光照、表情
- 排除: 遮挡严重、多人同框、模糊图

**训练参数**
```yaml
# Kohya SS config
pretrained_model: "Wan2.1-I2V"
resolution: 512
batch_size: 4
epochs: 50
lr: 1e-4
lr_scheduler: "cosine"
optimizer: "AdamW8bit"
network_module: "locon"
network_dim: 64
network_alpha: 32
noise_offset: 0.035
multires_noise_iterations: 6
```

**数据标注**
- 每个图片配 caption：`a photo of [V] person, [face description], [action description]`
- `[V]` 是触发词（如 `zhx` 或 `erxi`）
- 不要把所有图用同一个 caption

### 风格 LoRA

**数据要求**
- 数量: 50-100 张同一画风的完整画面
- 包含: 场景/人物/物体都要有
- 排除: 画风混杂的图

**训练参数**
```yaml
pretrained_model: "Wan2.1-T2V"  # T2V 底模更适合作风格
resolution: 512
batch_size: 4
epochs: 80
lr: 8e-5
network_dim: 128  # 风格需要更高的秩
network_alpha: 64
```

### Motion LoRA

**数据要求**
- 数量: 30-50 段短视频 (2-5s)
- 最好是相似运镜类型
- 分辨率统一

**训练要点**
- Motion LoRA 用 I2V 底模
- 数据标注中描述动作类型
- 效果不如 IP-Adapter 稳定，实验性质

## ControlNet 训练

### 什么时候需要训练 ControlNet
1. Wan 不支持原生 ControlNet（需要 SD → Wan 转换）
2. 特定场景需要专用控制器（如运镜控制器）
3. 需要同时控制多个条件

### 转换 SD ControlNet → Wan

```python
# 核心思路：把 SD ControlNet 的权重转成 Wan DiT 结构
# 参考 https://github.com/Wan-ComfyUI/controlnet-converter

from wan_controlnet_converter import convert_sd_to_wan

convert_sd_to_wan(
    sd_ckpt="control_sd15_canny.pth",
    output_path="wan_control_canny.safetensors",
    target_arch="wan-2.7b"
)
```

### 训练自定义 ControlNet

```bash
# 使用 AI-Toolkit
ait train \
    --config configs/wan_controlnet.yaml \
    --data data/motion_pairs/ \
    --output models/wan_motion_control/
```

### 训练数据准备
- 输入: 原始视频帧
- 条件: 提取的条件图（canny/pose/motion vector）
- 输出: 原始视频帧

## 训练工作流

```
Step 1: 数据采集
  ├── 人物 ID: 拍/找 20-50 张照片
  ├── 风格: 艺术家作品集 50-100 张
  └── 运镜: 剪辑视频片段 30 段

Step 2: 数据清洗
  ├── 去重 (duplicate detection)
  ├── 裁切/对齐 (aspect ratio uniform)
  └── 标注 (BLIP-2 / LLaVA 自动标注 + 手动修正)

Step 3: 训练
  ├── 参数: 参考上方参数表
  ├── 验证: 每 10 epoch 输出一次样本
  └── 调试: loss 曲线不降 → 降 lr / 检查数据

Step 4: 测试
  ├── ComfyUI 加载 LoRA
  ├── 与不用 LoRA 对比
  └── 双盲测试 (可选)
```

## 常见训练问题

### LoRA 过拟合
**表现**: 视频内容崩坏，过度像训练数据
**解决**:
- 降低 network_dim (64→32)
- 增加训练数据多样性
- 正则化: noise_offset > 0

### LoRA 欠拟合 (没效果)
**表现**: 加载和不加载看起来一样
**解决**:
- 增大 network_dim (64→128)
- 增加 epoch (50→80)
- 确认触发词在 prompt 中正确使用

### 训练 OOM
- 降低 batch_size (4→2→1)
- 降低分辨率 (512→384)
- 使用 gradient checkpointing
- 使用 fp16

## 推荐训练硬件

| 配置 | 训练速度 | LoRA 50 epoch | 说明 |
|------|---------|---------------|------|
| RTX 4090 24GB | ⭐⭐⭐⭐ | ~1.5h | 黄金配置 |
| RTX 4080 16GB | ⭐⭐⭐ | ~2.5h | batch=2 |
| RTX 4070 12GB | ⭐⭐ | ~4h | batch=1, fp16 |
| V100 32GB (你这台) | ⭐⭐⭐⭐ | ~1.5h | batch=4 无压力 |
| A100 80GB | ⭐⭐⭐⭐⭐ | ~30min | 专业用户 |

**你当前有 V100 32GB × 4 (GPU1/2 完全空闲)**，训练 Wan LoRA 绰绰有余。

---

## 完整生产管线（xianyu 项目实战总结）

从一张 base image 到可以交付的展示视频，完整 5 步流程：

### Step 1: Base Image 生成（SDXL）

**工具**: ComfyUI + realvisxlV50_v50Bakedvae.safetensors

```
CheckpointLoaderSimple (realvisxl)
  → CLIPTextEncode × 2
  → KSampler (steps=25, cfg=7.5, 832×480)
  → VAEDecode → SaveImage
```

**关键原则**：
- Base image 决定上限。Wan I2V 不能修复 base image 的缺陷——只能放大
- 明确 ethnicity/材质/风格，不要留给 Wan 猜
- s1 的液体要在 base image 里就光滑，s4 的面孔要在 base image 里就是东方人

### Step 2: I2V 视频生成（Wan2.1 + ComfyUI API）

**工具**: ComfyUI API + GGUF Q8_0 + per-sample 重启

见各场景 README.md 的完整节点链和参数。

**核心规则**：
- V100: GGUF only, per-sample ComfyUI restart
- 图片通过 API 上传，不通过文件系统
- 日志加 `-u` flag 看 tqdm 进度

### Step 3: 配音生成（edge-tts）

**工具**: edge-tts Python API（非 CLI）

```python
tts = edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural", rate="-10%")
await tts.save("voice.mp3")
```

- `rate="-10%"` 让语速稍慢，听起来更专业
- zh-CN-XiaoxiaoNeural = 温暖女声，适合广告
- CLI 的 `--rate -10%` 有解析 bug，用 Python API

### Step 4: 视频后制（ffmpeg）

**定帧扩展模式**（短 I2V + 长配音的标准解法）：

```
[1s 第一帧定格] → [I2V 视频播放] → [最后帧循环填满剩余时长]
                                    → [文字叠层(标题/副标题/定价/搜索词)]
                                    → [淡出]
```

ffmpeg filter chain 核心：
```bash
ffmpeg -stream_loop 1 -i video.mp4 -i voice.mp3 \
  -filter_complex "
    [0:v]trim=0:1,setpts=PTS-STARTPTS,fade=t=in:d=0.3[fs];
    [0:v]trim=1:vdur+1,setpts=PTS-STARTPTS[body];
    [0:v]trim=vdur:vdur+1,setpts=PTS-STARTPTS,loop=-1:1,trim=0:freeze_end,setpts=PTS-STARTPTS[fe];
    [fs][body][fe]concat=n=3:v=1:a=0[concat];
    [concat]drawtext=...:drawtext=...:drawtext=...[vout]
  " -map "[vout]" -map "[aout]" -t $adur -c:v libx264 -c:a aac output.mp4
```

### Step 5: 交付

- 检查视频可播放且音画同步
- 文件大小控制在 1-2MB（闲鱼/微信可直接发送）

### 时间预估（5 个 81 帧 I2V 视频，V100）

| 阶段 | 单个耗时 | 5 个总耗时 |
|------|---------|-----------|
| Base image (SDXL) | ~30s | ~3 min |
| I2V (GGUF, steps=15 avg) | ~22 min | ~110 min |
| Voiceover (edge-tts) | ~10s | ~1 min |
| Assembly (ffmpeg) | ~5s | ~1 min |
| **总计** | | **~2 hours** |

### 关键避坑清单（V100 特供）

1. ❌ fp8 safetensors → ✅ GGUF Q8_0
2. ❌ 同一 ComfyUI 实例连跑 → ✅ per-sample 重启
3. ❌ 文件系统 cp 图片 → ✅ API `/upload/image`
4. ❌ uni_pc sampler → ✅ euler + simple
5. ❌ 中文 prompt → ✅ 英文 + ethnicity 明确
6. ❌ nohup 无 -u → ✅ `python -u` 或直接终端运行
