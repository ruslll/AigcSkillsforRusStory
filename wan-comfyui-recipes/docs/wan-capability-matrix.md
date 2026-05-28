# Wan 2.1 能力边界矩阵（xianyu + bakery 实测版）

## 输入限制

| 输入类型 | 说明 | 建议 |
|---------|------|------|
| 图片（Image） | 任意尺寸，自动缩放，ComfyUI LoadImage 需 API 上传 | 推荐 16:9，832×480 为 V100 甜点 |
| 视频（Video） | 作为 motion reference | 长度 ≤ 5s，避免过度参考 |
| 文本（Text） | T2V / I2V prompt | **英文优先，中文不稳定** |
| 音频（Audio） | 仅 Wan2Audio 场景 | 需配合 AudioSync node |

## 输出规格（V100 32GB 实测）

| 输出类型 | 长度 | 分辨率范围 | V100 实测最大安全值 |
|---------|------|-----------|-------------------|
| Wan I2V GGUF Q8_0 | 5s (81帧) | 480p ~ 720p | 832×480, L=81, batch=1, VRAM 22.8GB |
| Wan I2V fp8 e4m3fn | — | — | **V100 上不可用 — 输出纯噪声** |

## 已知限制（V100 实测版，按致命度排序）

| 限制 | 严重度 | 说明 | 应对策略 |
|------|--------|------|---------|
| fp8 safetensors → 噪声 | 🔴 致命 | V100 SM70 无原生 fp8 tensor core，ComfyUI manual_cast 遗漏某些层 | **只用 GGUF Q8_0**，fp8 模型直接跳过 |
| VRAM 碎片化 → 二次生成失败 | 🔴 致命 | 同一 ComfyUI 实例跑完一次 I2V 后，17.4GB GGUF 模型无法重新加载，GPU 100% 但无进度 | 每个 sample 前 pkill + 重启 ComfyUI |
| 人物一致性 | 🔴 致命 | Wan 原生不保持人物 identity | faceid_weight ≥ 0.7，参考图正脸清晰 |
| 运动幅度 | 🟠 高 | 小运动稳定，大幅度易扭曲/畸变 | 大运动拆为小运动；prompt 强调 "subtle", "gentle", "micro-movements" |
| V100 PyTorch 版本兼容 | 🟠 高 | PyTorch 2.6+ cu124 移除 SM70 支持 | 锁定 PyTorch 2.5.1+cu121 |
| 物理接触/交互 | 🔴 致命 | Wan 无物理引擎，不理解物体间接触、碰撞、力传递。筷子夹菜悬空、手推门穿模、物体重叠不碰撞 | **禁止 prompt 写接触性动作**！只写物体各自独立运动。反面：`chopsticks picking up meat`；正面：`meat already in broth changing color` |
| 中文 prompt | 🟠 高 | Wan 训练数据以英文为主，中文理解差 | 英文 prompt + 双语对照 |
| 显存 | 🟡 中 | V100 32GB: GGUF Q8_0 占用 17.4GB，加 VAE+CLIP → ~22.8GB | 832×480 L=81 是安全上限；不加载多余模型 |
| 多角色同时运动 | 🟡 中 | 容易发生角色混淆 | 单角色先验证 |
| 面部细节 | 🟡 中 | 中远景面部可能模糊 | 添加 FaceDetailer 后处理 |

## 参数参考范围速查（V100 GGUF Q8_0 实测）

### WanI2V + KSampler

| 参数 | 推荐值 | 范围 | 说明 |
|------|--------|------|------|
| steps | 15-20 | 12-20 | 12=快速验证, 15=推荐, 20=高画质 |
| cfg | 6.0 | 5.5-7.0 | 产品展示 6.5, 人物肖像 5.5, 空镜 7.0 |
| shift | 8.0 | — | Wan2.1 标准值，不改 |
| sampler | euler | euler/dpmpp_2m | **不要用 uni_pc！flow matching 不兼容** |
| scheduler | simple | simple/sgm_uniform | simple 最稳定 |
| denoise | 1.0 | — | I2V 保持 1.0 |
| width × height | 832×480 | — | V100 甜点 |
| length | 81 | 41-81 | 5s @ 16fps |

### 实测推理速度（V100 32GB, GGUF Q8_0, 832×480 L=81）

| Steps | 速度 (s/step) | 总耗时 |
|-------|---------------|--------|
| 20 | ~87 | ~29 min |
| 15 | ~87 | ~22 min |
| 12 | ~87 | ~17 min |

### 模型选择决策树（关键！）

```
你的 GPU 是 V100 (SM70)?
  ├── 是 → 只能用 GGUF Q8_0
  │     ├── UnetLoaderGGUF + wan2.1-i2v-14b-480p-Q8_0.gguf ✅
  │     └── fp8 safetensors → 噪声 ❌
  └── 否（A100/H100/RTX4090+）
        ├── fp8 e4m3fn safetensors ✅（更快）
        └── GGUF Q8_0 ✅（也行）
```
