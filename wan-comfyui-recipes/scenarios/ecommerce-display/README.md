# 场景 03 — 电商产品展示 (E-commerce Display)

## 适用需求

"给产品做个 360 度展示视频"
"一张产品图，生成旋转展示"
"淘宝主图视频 / 闲鱼商品展示 / 跨境独立站"

## 前置条件

- [ ] Wan 2.1 I2V GGUF Q8_0 模型（V100 必须用 GGUF）
- [ ] 产品图：白底或深色背景，产品居中，光照均匀
- [ ] 分辨率 832×480
- [ ] 显存 ≥ 23GB（GGUF 17.4GB + VAE + CLIP）

## 节点编排（标准节点链）

```
UnetLoaderGGUF (wan2.1-i2v-14b-480p-Q8_0.gguf)
       ↓
CLIPLoader (umt5_xxl_fp16, type=wan)
       ↓
LoadImage (产品图, API上传)
       ↓
CLIPTextEncode × 2 (positive + negative)
       ↓
ModelSamplingSD3 (shift=8.0)
       ↓
WanImageToVideo (832×480, L=81, batch=1)
       ↓
KSampler (euler + simple, seed=42+, steps=15-20, cfg=6.5)
       ↓
VAELoader (wan_2.1_vae) → VAEDecode
       ↓
VHS_VideoCombine (16fps, h264, crf=19, yuv420p)
```

### 关键节点说明

| 节点 | 作用 | 注意事项 |
|------|------|---------|
| UnetLoaderGGUF | 加载 GGUF 量化模型 | V100 必用，不要用 fp8 |
| LoadImage | 加载产品图 | **必须 API 上传** `/upload/image`，不能直接 cp |
| WanImageToVideo | I2V 核心：图像→视频条件 | L=81 (5s @ 16fps) |
| KSampler | Flow Matching 采样 | **euler+simple**，不要 uni_pc |
| VHS_VideoCombine | 输出 h264 mp4 | crf=19 平衡质量/大小 |

## 参数标定（xianyu s1 香水瓶实测）

### 场景特化参数

| 参数 | 低保底 | 推荐 | 高画质 | 翻车边界 |
|------|--------|------|--------|---------|
| steps | 12 | 15 | 20 | <10 画面模糊 |
| cfg | 6.0 | 6.5 | 7.0 | >8.0 过曝/颜色失真 |
| seed | 固定 42 | 固定 + 偏移 | 多个 seed 挑选 | — |
| length | 41 | 81 | 81 | >81 OOM |
| width×height | 640×360 | 832×480 | 832×480 | >832×480 OOM |

### 推荐首次测试参数

```
steps: 15, cfg: 6.5, seed: 42, L: 81, 832×480
sampler: euler, scheduler: simple
```

## Prompt 工程

### 正 Prompt 结构（5 段式）

```
[运动方式] + [产品细节] + [光影/材质] + [氛围] + [风格锚定]

示例（香水瓶）：
"A luxury perfume bottle slowly rotating clockwise on a dark marble surface, "
"silky golden liquid smoothly flowing inside the glass, subtle light caustics "
"shifting across the faceted crystal stopper, a few tiny golden particles "
"floating gently upward, soft spotlight creating elegant edge highlights, "
"smooth continuous slow motion, cinematic product commercial, "
"single continuous shot, 4K quality"
```

### 运动描述词库

| 效果 | 关键词 |
|------|--------|
| 旋转展示 | `slowly rotating clockwise`, `smooth orbit`, `gentle spin` |
| 推镜 | `slow dolly forward`, `smooth push-in`, `cinematic dolly` |
| 静止微动 | `barely moving`, `subtle floating particles`, `light shifting` |
| 缩放 | `slow zoom`, `gradual reveal` |

### 负 Prompt 结构（两类叠加）

```
# 通用质量排除（所有场景共用）
"low quality, blurry, distorted, ugly, watermark, text, letters, "
"static, still image, jpeg artifacts, oversaturated, cartoon, painting, "
"jump cut, abrupt transition, camera shake, teleporting objects"

# 产品场景特化
"fast rotation, sudden movement, objects appearing or disappearing, "
"multiple bottles, background change, harsh glare, "
"granular texture in liquid, bubbles, cloudy glass, frosted glass"
```

### 产品场景特化负 Prompt 要点

| 产品类型 | 额外负 prompt |
|---------|-------------|
| 液体/玻璃 | `granular texture, caviar, fish eggs, bubbles, cloudy glass, frosted glass` |
| 金属/珠宝 | `dull surface, scratched, tarnished, plastic-looking, matte` |
| 电子产品 | `screen flickering, broken display, dust on surface, fingerprints` |
| 食品 | `overcooked, burnt, frozen, fake plastic food, unappetizing color` |

## 已验证的经验

### 液体产品的教训

- **v1 翻车**：香水瓶内液体出现颗粒状纹理，像鱼子酱
- **根因**：Wan 倾向于给表面加纹理细节，对液体/玻璃等光滑材质是反向效果
- **修复**：负 prompt 明确排除 `granular texture, caviar, fish eggs, dots, bubbles, cloudy glass`
- **base image 也很重要**：SDXL 生成的 base image 中液体必须是光滑的。如果 base image 就有颗粒感，I2V 会放大它。

### 产品旋转

- "slowly rotating clockwise" 比 "360 degree rotation" 更稳定
- 转速取决于 prompt 中的速度词 + seed。同一 seed 的不同 prompt 可能转速不同
- 背景保持完全静止是正常的——I2V 主要运动在产品区域

### V100 时间预估

| Steps | 时间 | 用途 |
|-------|------|------|
| 12 | ~17 min | 快速验证 prompt |
| 15 | ~22 min | 推荐（质量/时间平衡） |
| 20 | ~29 min | 最终出片 |

## 常见翻车

见 `翻车记录.md`
