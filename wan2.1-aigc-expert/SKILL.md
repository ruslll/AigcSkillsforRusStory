---
name: wan2.1-aigc-expert
description: |
  Wan2.1 I2V AIGC 专家技能 — 硬编码 Wan2.1/ComfyUI/V100 完整知识体系。用于调试 Wan2.1 图生视频、理解模型架构、排查噪声输出、优化工作流。涵盖 DiT 架构、Flow Matching、WanVAE、I2V conditioning 流程、ComfyUI 原生节点 vs Kijai wrapper、V100 GPU 兼容性、fp8 模型加载、采样器选择。
  When the user asks about Wan2.1, I2V noise, ComfyUI video generation, V100 GPU issues, or any AIGC video debugging — use this skill.
user-invocable: false
---

# Wan2.1 I2V — AIGC 专家知识库

## 1. 硬件环境

### GPU 服务器 (122.226.67.122:40022)

| 项目 | 值 |
|------|-----|
| GPU | 4× Tesla V100-PCIE-32GB (128GB 总显存) |
| Compute Capability | 7.0 (Volta) |
| NVIDIA Driver | 580.159.03 |
| System CUDA | 13.0 |
| RAM | 257 GB |
| OS | Ubuntu (Linux) |
| Python | 3.12 (系统), 3.11 (ComfyUI venv) |

### V100 关键限制

- **Flash Attention 不可用**: V100 是 SM70，Flash Attention 2 最低要求 SM80 (Ampere)。无法安装 flash_attn。
- **fp8 不支持原生计算**: V100 无 fp8 tensor core。fp8 模型需通过 `manual_cast` 转为 fp16 推理。
- **xformers 未安装**: ComfyUI venv 无 xformers。注意力后端回退为 PyTorch SDPA (`torch.nn.functional.scaled_dot_product_attention`)。
- **PyTorch 2.5.1+cu121**: 支持 SM70 的 PyTorch 预编译版本。注意 PyTorch 2.6+ cu124/cu128 已移除 SM70 支持！
- **SageAttention 不可用**: 需要额外安装，未安装。

### PyTorch CC 版本对照 (重要!)

| PyTorch 版本 | CUDA | SM70 支持 | 说明 |
|-------------|------|-----------|------|
| 2.5.1+cu121 | 12.1 | YES | 当前 ComfyUI venv 使用 ✅ |
| 2.11.0+cu128 | 12.8 | NO | 系统 Python 安装，V100 不可用 ❌ |
| 2.6.0+cu118 | 11.8 | YES | 曾用版本 (comfy_patch.log) |
| 2.4.x+cu121 | 12.1 | YES | 备选方案 |
| 2.5.x+cu124 | 12.4 | NO | SM70 在 cu124 中被移除 |

**验证 SM70 支持**: `python -c "import torch; torch.randn(1).cuda(); print('OK')"` — 如果报 `no kernel image available` 则不支持 SM70。

---

## 2. Wan2.1 架构要点

### 2.1 模型概览

Wan2.1 是阿里巴巴通义实验室的 DiT (Diffusion Transformer) 视频生成模型。14B 参数。

| 属性 | 值 |
|------|-----|
| 架构 | DiT (Diffusion Transformer) |
| 训练目标 | Flow Matching |
| Transformer 层数 | 40 |
| Hidden dim | 5120 |
| FFN dim | 13824 |
| Freq dim | 256 |
| Attention heads | 40 |
| Head dim | 128 |
| 输入维度 (T2V) | 36 channels: 16 noise latent + 16 VAE-encoded image + 4 mask |
| 输入维度 (I2V) | 36 channels（同上） |
| Latent channels | 16 (VAE 压缩) |

### 2.2 Flow Matching (不是传统 Diffusion!)

Wan2.1 使用 Flow Matching 而非传统 DDPM/DDIM 扩散:
- **Flow Matching 目标**: 预测 velocity field v = x_1 - x_0（从噪声到数据的直线路径）
- **与传统 diffusion 的区别**: Flow matching 预测的是速度场，不是噪声 (epsilon)
- **Sigma/Shift 调度**: 使用 SD3 风格的 shift 参数 (shift=8.0)，通过 `ModelSamplingSD3` 节点应用
- **model_type**: ComfyUI log 应显示 `model_type FLOW`，如果显示 `model_type EPS` 则配置有误

### 2.3 3D RoPE (Rotary Position Embeddings)

- 同时编码时间和空间位置
- 时间轴: 每帧一个位置
- 空间轴: 每个像素位置一个编码
- 在 attention 计算前应用到 Q,K 张量

### 2.4 WanI2VCrossAttention (I2V 特有)

与标准 cross-attention 不同，I2V 使用双路注意力:
```python
# 标准 cross-attention (text)
x = optimized_attention(q, k_text, v_text, heads=heads)

# I2V 额外图像注意力
img_x = optimized_attention(q, k_img, v_img, heads=heads)
x = x + img_x  # 加法融合！
```
- k_img/v_img 来自独立的 MLPProj 层（不是共享的 text 投影）
- 图像特征通过加法与文本特征融合

### 2.5 WanVAE

- 3D 因果卷积 (时间+空间)
- 压缩比: 4× temporal × 8× spatial × 8× spatial
- Latent channels: 16
- 因果卷积: 第 t 帧只能看到 ≤t 的历史帧，不能看到未来帧
- dtype: torch.float32 (VAE 始终使用 float32)

---

## 3. ComfyUI 环境

### 3.1 安装路径

| 路径 | 说明 |
|------|------|
| `~/aigc_agent/comfyui/` | ComfyUI 根目录 |
| `~/aigc_agent/comfyui/venv/` | Python 3.11 虚拟环境 |
| `~/aigc_agent/comfyui/models/diffusion_models/` | UNet/DiT 模型 |
| `~/aigc_agent/comfyui/models/text_encoders/` | T5/CLIP 编码器 |
| `~/aigc_agent/comfyui/models/vae/` | VAE 模型 |
| `~/aigc_agent/comfyui/models/clip_vision/` | CLIP Vision 模型 |
| `~/aigc_agent/comfyui/comfy_extras/nodes_wan.py` | 原生 Wan2.1 节点实现 |
| `~/aigc_agent/comfyui/comfy/model_base.py` | WAN21 类定义 |
| `~/aigc_agent/comfyui/comfy/supported_models.py` | 模型配置 (WAN21_T2V, WAN21_I2V) |
| `~/aigc_agent/comfyui/comfy/ldm/wan/model.py` | Wan2.1 Transformer 实现 |

### 3.2 启动命令

```bash
cd ~/aigc_agent/comfyui
venv/bin/python main.py --listen 0.0.0.0 --port 8188
```

### 3.3 自定义节点

- `ComfyUI-VideoHelperSuite` (VHS_VideoCombine)
- `ComfyUI-ReActor` (换脸)
- `websocket_image_save.py`
- `ollama_llm.py`

未安装的节点 (可选):
- `ComfyUI-WanVideoWrapper` (Kijai) — 网络不可达，未安装
- `ComfyUI-GGUF` — 已安装（UnetLoaderGGUF 测试失败）
- `ComfyUI-KJNodes`

### 3.4 缺失依赖 (非关键)

以下模块导入失败但不影响 Wan2.1:
- `nodes_canny.py` — 缺失 kornia
- `nodes_morphology.py` — 缺失 kornia
- `nodes_glsl.py` — 缺失 OpenGL
- `nodes_math.py` — 缺失 simpleeval

---

## 4. 模型文件

### 4.1 主模型

| 文件 | 路径 | 大小 | 类型 |
|------|------|------|------|
| `wan2.1_i2v_480p_14B_fp8_e4m3fn.safetensors` | `diffusion_models/` | 16.4 GB | fp8 e4m3fn, I2V |
| `wan2.1-i2v-14b-480p-Q8_0.gguf` | `diffusion_models/` | 18.1 GB | GGUF Q8_0, I2V |
| `wan2.1_t2v_1.3B_fp16.safetensors` | `diffusion_models/` | 2.8 GB | fp16, T2V |

### 4.2 编码器/VAE

| 文件 | 路径 | 大小 |
|------|------|------|
| `umt5_xxl_fp16.safetensors` | `text_encoders/` | ~11 GB |
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | `text_encoders/` | ~6 GB |
| `wan_2.1_vae.safetensors` | `vae/` | ~242 MB |
| `clip_vision_h.safetensors` | `clip_vision/` | ~1.2 GB |

### 4.3 模型加载详情

fp8 模型加载:
```
model weight dtype torch.float8_e4m3fn, manual cast: torch.float16
model_type FLOW
loaded: 15636.32 MB (15.6 GB)
```

GGUF Q8_0 模型加载:
```
gguf qtypes: F32 (823), Q8_0 (480)
model weight dtype torch.float16, manual cast: None
loaded: 17431.51 MB (17.4 GB)
```

fp16 1.3B T2V 模型加载:
```
model weight dtype torch.float16, manual cast: None
loaded: 2706.18 MB (2.7 GB)
```

### 4.4 采样性能

| 模型 | 步数 | 速度 (s/step) | 总时间 |
|------|------|---------------|--------|
| I2V 14B fp8 | 15 | ~45 | ~11.5 分钟 |
| I2V 14B GGUF | 15 | ~46 → ~21 (缓存) | ~11.5 → ~5.5 分钟 |
| I2V 14B (缓存后) | 15 | ~17-23 | ~5.5 分钟 |
| T2V 1.3B fp16 | 15 | ~0.23 | ~3 秒 |
| T2V 1.3B fp16 | 5 | ~17-22 | ~1.8 分钟 |

### 4.5 fp8 safetensors 模型已知问题 (2026-05-26 确认)

**fp8 safetensors 模型 (`wan2.1_i2v_480p_14B_fp8_e4m3fn.safetensors`) 在 V100 上产生噪声输出！**

诊断结论：
- fp8 模型通过 `UNETLoader` 加载 → manual_cast fp8→fp16 → model_type FLOW ✓
- 所有代码路径正常，conditioning 生效（不同 seed/prompt 产生不同输出）
- VAE、text encoder、clip_vision 均正常
- 但输出帧被 qwen3-vl 判定为 NOISE，像素统计 std~51（真实图像应为 std~70）

**解决方案：使用 GGUF Q8_0 模型**

- GGUF 模型 (`wan2.1-i2v-14b-480p-Q8_0.gguf`) 通过 `UnetLoaderGGUF` 加载
- 直接加载为 fp16，无需 manual_cast（`manual cast: None`）
- 输出帧被 qwen3-vl 确认为 COHERENT bakery interior scene
- 像素统计 std~71（与真实图像相同）
- GGUF 是 823 个 F32 + 480 个 Q8_0 tensors 的混合精度格式

**重要：所有 I2V 生成必须使用 GGUF Q8_0 模型，禁止使用 fp8 safetensors！**

---

## 5. I2V Conditioning 流程

### 5.1 WanImageToVideo 节点 (comfy_extras/nodes_wan.py)

```python
class WanImageToVideo:
    @classmethod
    def execute(cls, positive, negative, vae, width, height, length,
                batch_size, clip_vision_output, start_image):
        # Step 1: 创建零 latent
        latent = torch.zeros([B, 16, ((L-1)//4)+1, H//8, W//8])

        # Step 2: 编码 start_image 为 latent
        start_image = common_upscale(start_image, width, height, "bilinear", "center")
        image = torch.ones((length, height, width, start_image.shape[-1])) * 0.5
        image[:start_image.shape[0]] = start_image  # 第一帧放 start_image
        concat_latent_image = vae.encode(image[:, :, :, :3])  # VAE 编码

        # Step 3: 创建 mask (全 1，但第一帧对应的 latent 位设为 0)
        mask = torch.ones((1, 1, latent.shape[2], latent.shape[3], latent.shape[4]))
        mask[:, :, :((start_image.shape[0] - 1) // 4) + 1] = 0.0

        # Step 4: 注入 concat_latent_image 和 concat_mask 到 conditioning
        positive = conditioning_set_values(positive, {
            "concat_latent_image": concat_latent_image,
            "concat_mask": mask
        })
```

### 5.2 concat_cond 流程 (comfy/model_base.py WAN21 class)

```python
def concat_cond(self, noise, cond):
    # noise: [B, 16, T, H, W] (16 latent channels)
    # 输出: [B, 36, T, H, W] (16 noise + 16 image + 4 mask)

    extra_channels = patch_embedding.weight.shape[1] - noise.shape[1]  # 36 - 16 = 20

    concat_latent_image = cond.get("concat_latent_image")  # 16 channels
    mask = cond.get("concat_mask")  # 4 channels (from mask shape)

    # 对 image latent 的每个 16 通道切片做 process_latent_in
    image = torch.zeros_like(noise)  # 先填充噪声 latent shape
    image = rearrange(image, ...)  # 重排

    for i in range(0, concat_latent_image.shape[1], 16):
        chunk = concat_latent_image[:, i:i+16]
        chunk = self.process_latent_in(chunk)  # patch_embedding 类似的投影
        image[:, :, i:i+16] = chunk

    # mask 上采样匹配空间维度
    mask = F.interpolate(mask, size=noise.shape[-2:])

    # 最终 concat: [noise, mask, image] = 16+4+16 = 36 channels
    return torch.cat((mask, image), dim=1)
```

这个流程中的任何错误（VAE 编码错误、mask 维度错误、patch_embedding 不匹配）都会导致噪声输出。

### 5.3 KSampler 输入

KSampler 使用 WanImageToVideo 的输出:
- `positive`: ["9", 0] → 包含 concat_latent_image + concat_mask 的 conditioning
- `negative`: ["9", 1] → 同上但条件是 negative
- `latent_image`: ["9", 2] → 零 latent

---

## 6. Native vs Kijai Wrapper

### 6.1 Kijai 自己的话

> "Short answer: Unless it's a model/feature not available yet on native, you shouldn't [use the wrapper]. The idea isn't to compete or even offer alternatives to everything available in native workflows."

**原生节点应该可以正常工作** — 这是 Kijai 本人的结论。

### 6.2 何时用 Wrapper

| 需要 Wrapper 的情况 | 不需要 Wrapper 的情况 |
|---------------------|---------------------|
| Wan2.2 Animate | 标准 I2V/T2V |
| VACE, Phantom, ATI | 基本视频生成 |
| SkyReels, Fun-Control | 我们的 bakery 项目 |
| MAGREF, EchoShot | — |

### 6.3 Wrapper 已知问题

- 更多 VRAM 消耗 (OOM 更频繁)
- LoRA 加载可能 OOM
- 文本编码截断到 512 tokens
- 对我们而言没必要且更难调试

---

## 7. 已知问题与排查清单

### 7.1 首选模型：GGUF Q8_0（2026-05-26 确认）

**I2V 14B fp8 safetensors 在 V100 上产生噪声，GGUF Q8_0 正常工作！**

工作流必须使用：
- 模型：`wan2.1-i2v-14b-480p-Q8_0.gguf`（18.1 GB）
- 节点：`UnetLoaderGGUF`（非 `UNETLoader`）
- 采样器：`euler` + `simple`（推荐用于 flow matching）
- Shift: 8.0
- CFG: 6.0
- Steps: 20 (生产质量), 10 (快速测试)
- L=81 (5秒), L=33 (2秒测试)

GGUF 加载特征：
- `gguf qtypes: F32 (823), Q8_0 (480)` — 混合精度
- `model weight dtype torch.float16, manual cast: None` — 直接 fp16，无转换
- 加载大小：17.4 GB (比 fp8 的 15.6 GB 大 1.8 GB)

### 7.2 I2V 噪声输出 — 可能原因 (按概率排序)

| # | 原因 | 证据 | 修复 |
|---|------|------|------|
| 1 | **VRAM latent 残留** | ComfyUI issue #11270: 第一代正常、后续噪声 | 重启 ComfyUI / 加 memory clear 节点 / `torch.cuda.empty_cache()` |
| 2 | **fp8 manual_cast 问题** | V100 无原生 fp8，manual_cast 可能遗漏某些层 | 试 fp16 模型 (需要更大的模型文件) 或 GGUF |
| 3 | **CLIP Vision 模型不匹配** | clip_vision_h.safetensors 版本/来源问题 | 重新下载官方模型 |
| 4 | **VAE 编码错误** | start_image 的 VAE 编码产生垃圾 latent | 检查 VAE 模型文件完整性 |
| 5 | **TeaCache 冲突** | Wan2.1 I2V + TeaCache 会产生噪声 | **我们的工作流未使用 TeaCache，排除** |
| 6 | **sampler/scheduler 不兼容** | uni_pc + simple 在 flow matching 上可能有问题 | 换 euler + simple 或 dpm++2m + sgm_uniform |
| 7 | **concat_cond 维度错误** | mask/image latent concat 顺序/维度有误 | 检查日志中的 patch_embedding weight shape |

### 7.2 排查标准流程

```
1. 重启 ComfyUI (清 VRAM)
2. 换 sampler: uni_pc → euler
3. 换 scheduler: simple → sgm_uniform
4. 去掉 clip_vision (设为 None) — 测试是否 clip_vision 导致
5. 检查 workflow 节点连接是否正确
6. 试 fp16 模型（如可用）
7. 检查生成日志是否有 WARNING/ERROR
8. 确认所有模型文件来自官方源
```

### 7.3 ComfyUI 日志关键标记

看 `/tmp/comfyui2.log` (当前运行) 或 ComfyUI 输出:

```
model_type FLOW          ← 正确: flow matching
model_type EPS           ← 错误: 用了传统 diffusion 预测头
manual cast: torch.float16  ← fp8 模型转换为 fp16 (正常)
100%|██████████| 15/15 [11:22<00:00, 45.53s/it]  ← KSampler 完成
Prompt executed in 00:12:00  ← 总耗时
```

### 7.4 T2V 测试是无效的诊断

1.3B T2V 模型 "work" 不能证明 14B I2V 应该 work:
- 1.3B vs 14B: 不同的模型架构和参数
- T2V vs I2V: 不同的 conditioning 路径
- fp16 vs fp8: 不同的数据类型处理
- 输入维度: T2V 只用16通道噪声，I2V 用36通道 (16噪声+16图像+4mask)

---

## 8. 当前工作流分析 (gen_i2v.py)

### 8.1 节点配置

| 节点 | 类型 | 关键参数 |
|------|------|----------|
| UNET 加载 | UNETLoader | weight_dtype=default, fp8 模型 |
| CLIP 加载 | CLIPLoader | type=wan, umt5_xxl_fp16 |
| CLIP Vision | CLIPVisionLoader | clip_vision_h.safetensors |
| 图像加载 | LoadImage | scene1_bakery_empty.png |
| 文本编码 | CLIPTextEncode | positive + negative |
| SD3 Shift | ModelSamplingSD3 | shift=8.0 |
| I2V | WanImageToVideo | 832x480, L=33, clip_vision_output 连接 |
| 采样 | KSampler | uni_pc, simple, steps=15, cfg=6.0 |
| VAE | VAELoader + VAEDecode | wan_2.1_vae.safetensors |
| 视频合并 | VHS_VideoCombine | 16fps, h264, crf=19 |

### 8.2 与官方工作流的差异

官方工作流 vs 我们的 gen_i2v.py:
- 官方使用 `Load Diffusion Model` 而不是 `UNETLoader`
- 官方文本编码器推荐 `umt5_xxl_fp8_e4m3fn_scaled` (更小)，我们用的是 fp16 版本
- sampler/scheduler 官方未硬性规定，但我们用的 uni_pc+simple 可能对 flow matching 不理想

---

## 9. 工作流最佳实践

### 9.1 Sampler/Scheduler 推荐

对于 Wan2.1 Flow Matching:
- **推荐**: euler + simple, dpmpp_2m + sgm_uniform
- **不推荐**: uni_pc (为传统扩散设计，flow matching 上行为未验证)
- **CFG**: 6.0 适用于 15 steps
- **Shift**: 8.0 (Wan2.1 标准值)

### 9.2 帧数/分辨率

- L=33: 2 秒 @ 16fps
- L=81: 5 秒 @ 16fps
- 832×480: 标准 480p
- 16fps: 播放流畅

### 9.3 fp8 模型使用

- UNETLoader weight_dtype 设为 "default" 让 ComfyUI 自动处理
- ComfyUI 会检测 fp8 并执行 manual_cast 到 fp16
- V100 上 fp8 推理比 fp16 慢 (无原生 fp8 compute)，但显存占用更低

### 9.4 I2V 工作流节点模板

标准 GGUF I2V 工作流：UnetLoaderGGUF → CLIPLoader(type=wan) → LoadImage → CLIPTextEncode×2 → ModelSamplingSD3(shift=8.0) → WanImageToVideo(L=81, 832×480) → KSampler(euler, simple, steps=15, cfg=6.0) → VAELoader → VAEDecode → VHS_VideoCombine(16fps, h264, crf=19)

**LoadImage 必须从 ComfyUI 的 `input/` 目录加载**，不是项目目录。新生成的 base image 要先 `cp` 到 `~/aigc_agent/comfyui/input/`。

---

## 10. 关键文件与路径

### 10.1 项目文件

| 路径 | 说明 |
|------|------|
| `~/wan_bakery_demo/gen_i2v.py` | I2V 工作流生成脚本 |
| `~/wan_bakery_demo/01_scene_images/` | 7 张 V7 版 base images |
| `~/wan_bakery_demo/02_video_clips/` | 输出视频 |
| `~/wan_bakery_demo/workflows/` | 导出的 ComfyUI JSON 工作流 |

### 10.2 ComfyUI 日志

| 路径 | 说明 |
|------|------|
| `/tmp/comfyui2.log` | 当前 ComfyUI stdout |
| `~/aigc_agent/comfyui/comfy_live.log` | 旧日志 (5月7日, 已归档) |
| `~/aigc_agent/comfyui/comfyui12.log` | 历史日志 |

### 10.3 参考链接

- ComfyUI Wan2.1 官方教程: https://docs.comfy.org/tutorials/video/wan/wan-video
- Kijai WanVideoWrapper: https://github.com/kijai/ComfyUI-WanVideoWrapper
- ComfyUI Issue #11270 (连续生成噪声): https://github.com/Comfy-Org/ComfyUI/issues/11270
- Wan2.1 官方仓库: https://github.com/Wan-Video/Wan2.1
- Flash Attention V100 不支持: https://github.com/Dao-AILab/flash-attention/issues/1760
- Wan2.1 Flash Attention 需求: https://github.com/Wan-Video/Wan2.1/issues/188

---

## 11. 调试命令速查

```bash
# ComfyUI 状态
curl -s http://localhost:8188/system_stats | python3 -m json.tool

# ComfyUI venv
source ~/aigc_agent/comfyui/venv/bin/activate

# 检查 PyTorch SM70 支持
~/aigc_agent/comfyui/venv/bin/python3 -c "import torch; print(torch.cuda.get_device_capability(0)); t=torch.randn(1).cuda(); print('CUDA OK')"

# 查看 ComfyUI 进程
ps aux | grep "main.py" | grep -v grep

# 查看 GPU 使用
nvidia-smi

# 查看最新日志
tail -f /tmp/comfyui2.log

# 重启 ComfyUI
pkill -f "main.py --listen"
cd ~/aigc_agent/comfyui && nohup venv/bin/python main.py --listen 0.0.0.0 --port 8188 > /tmp/comfyui2.log 2>&1 &
```

---

## 12. I2V 生产实战经验 (2026-05-27 验证)

### 12.1 Base Image 是第一性原理

**I2V 不能修复错误的 base image。** 如果 base image 是数码办公室，即使 prompt 写"烘焙台"，输出第一帧仍然是办公室——模型从 base image 开始去噪，无法跨越语义鸿沟。

- 每一帧都必须从正确的 base image 出发
- 生成 base image 后必须验证内容是否正确（用 vision model 检查）
- V7 base images 由 RealVisXL v5 生成，prompt 必须精确描述场景

**教训**: Scene 4 的 gen_v7.py prompt 写了"Dark futuristic cyberpunk video editing workstation"，导致 I2V 无论怎么调 prompt 都修不好。根本修法是重新生成正确的 base image。

### 12.2 Prompt 关键词陷阱

I2V 的 T5 文本编码器对某些词有意外理解：

| 关键词 | 预期效果 | 实际效果 | 修复 |
|--------|---------|---------|------|
| `montage-style` | 蒙太奇剪辑风格 | 模型试图做跳跃剪辑，画面不连贯 | 改为 `single continuous shot` |
| `steam rising` | 杯中一缕蒸汽 | 整个画面被白雾笼罩 | 去掉 steam，negative 加 `fog, haze, heavy smoke, mist` |
| `delicate` | 细腻的 | 被忽略或产生模糊 | 用更具体的词如 `thin wisp of` |

### 12.3 逆提示词策略

Negative prompt 必须针对性地排除已知问题：

```
通用 negative（始终使用）:
"low quality, blurry, distorted, ugly, watermark, text, letters, characters,
static, still image, no motion, jpeg artifacts, oversaturated, cartoon, painting"

场景特定的 negative（根据实际输出追加）:
"fog, haze, heavy smoke, mist"         ← Scene 1 蒸汽过大
"office, computer, digital screen, 
 keyboard, modern office furniture"     ← Scene 4 跑偏到办公室
"jump cut, montage edit, abrupt 
 transition, teleporting objects"      ← Scene 4 动作不连贯
"neon lights, cyberpunk, futuristic"   ← Scene 4 base image 错误
```

### 12.4 连续生成 — 模型卸载问题

ComfyUI 在每次生成完成后**完全卸载模型**（日志: `Unloaded partially: 9395.00 MB freed, 0.00 MB remains loaded`）。每个 scene 都重新加载 17.4GB 模型，耗时 30-60s。

- 6 个 scene = 6 次重复加载 = 3-6 分钟浪费
- Python 脚本用 `nohup python3` 时 stdout **完全缓冲**，不加 `-u` flag 无法看到实时输出
- 解决方法: `python3 -u script.py` 或 `PYTHONUNBUFFERED=1`

### 12.5 实测速度数据 (V100, L=81)

| 模型 | Steps | 实测速度 | 总时间 | 文件大小 |
|------|-------|---------|--------|---------|
| I2V 14B GGUF Q8_0 | 15 | 86-106s/it | 22-26 min | 600KB-1.5MB |
| RealVisXL v5 (base image) | 30 | ~6.5it/s | ~18s | 500-750KB |

832×480, L=81 (5s@16fps), h264 CRF 19 的文件大小主要取决于画面运动量和复杂度。低运动场景 (Scene 2, 595KB) 到高运动场景 (Scene 4, 1.5MB) 差异可达 3 倍。

### 12.6 DiT 模型文字限制

**所有 DiT 视频模型（包括 Wan2.1）都无法生成可读文字，中文尤甚。** 这是 diffusion transformer 的本质限制：latent 空间没有字符级表示，像素级生成文字必然乱码。

- 手机屏幕、招牌、任何需要文字的地方 → **必须后期合成**
- 不要在 prompt 里要求 readable text / Chinese characters，不可能实现
- prompt 里的 `text, letters, characters` 应该放在 **negative** 里

### 12.7 手机 UI 后期合成方案

手机屏幕文字乱码的修复方法，按优先级：

**方案 A（推荐）: ffmpeg `perspective=sense=1` 透视变换**

```bash
# 1. 生成手机 UI 图片（高分辨率，推荐 390×844 或类似手机比例）
# 2. 找到手机屏幕 4 个角在视频帧中的坐标
# 3. ffmpeg perspective filter 做透视映射

ffmpeg -i video.mp4 -i phone_ui.png -filter_complex "
  [1:v]format=rgba,
   scale=PHONE_W:PHONE_H,
   pad=PHONE_W+4:PHONE_H+4:2:2:black@0,
   perspective=
     x0=REL_TL_X:y0=REL_TL_Y:
     x1=REL_TR_X:y1=REL_TR_Y:
     x2=REL_BR_X:y2=REL_BR_Y:
     x3=REL_BL_X:y3=REL_BL_Y:
     sense=1:interpolation=1[warped];
  [0:v][warped]overlay=POS_X:POS_Y:enable='between(t,START,END)':format=auto
" output.mp4
```

坐标计算（以 bounding box 为基准）：
```
MIN_X = min(corner_xs), MIN_Y = min(corner_ys)
PHONE_W = MAX_X - MIN_X
PHONE_H = MAX_Y - MIN_Y
REL_TL_X = TL_X - MIN_X + 2  (其他角同理)
POS_X = MIN_X - 2
```

pad 加 2px 透明边框防止边缘溢出（ffmpeg perspective 不支持 background color 选项）。

**方案 B（简单）: ffmpeg overlay 固定位置**
- 适合手机基本不动、视角垂直的场景
- 200×340 overlay PNG 按时间窗口叠加
- 缺点：无透视、位置靠手工调整

**手机角检测**：
- 蓝光分析（Section 12.7 原方案）在 Wan2.1 AI 生成的帧上不可靠（手机屏幕色调不定）
- 推荐：用 qwen3-vl:8b 看图定位（但 8B 模型可能超时）
- 最可靠：人工在 GIMP 中打开帧，测量 4 角坐标
- camera 稳定 + tripod 模式可锁定画面减少手机位移

### 12.8 配音 — edge-tts 语音选择

**重要经验**：不同场景需要不同情感的声音。

| 语音 | 性别 | 风格 | 适用场景 |
|------|------|------|----------|
| `zh-CN-XiaoxiaoNeural` | 女 | **温暖** | **面包房/餐饮/温情广告（首选）** |
| `zh-CN-YunxiNeural` | 男 | 叙事/阳光 | 新闻/纪录片/理性广告 |
| `zh-CN-YunjianNeural` | 男 | 激情 | 体育/促销/快节奏广告 |
| `zh-CN-YunyangNeural` | 男 | 专业 | 企业/科技 |
| `zh-CN-XiaoyiNeural` | 女 | 活泼 | 动漫/年轻化 |

**配音情感关键**：
- edge-tts SSML 受限：仅支持 `prosody` (rate/pitch/volume)，不支持 `mstts:express-as` 情绪标签
- **脚本内容决定情感上限**：标点触发自然韵律边界，词语选择暗示情绪
- 慢速 = 更温暖：`rate="-10%"` 适合温情广告
- 女声天然比男声情感丰富（edge-tts 中文范围内）
- Xiaoxiao 是唯一标注"温暖"的语音，即使相同脚本也更有情感

**推荐参数**：
```bash
edge-tts --voice zh-CN-XiaoxiaoNeural --rate -10% --pitch +0Hz
```

### 12.9 文件规格与编码

最终成片规格（已验证）：
- 30.375s = 6 × 5.0625s (81 frames @ 16fps)
- 832×480, h264 CRF 21, AAC 128kbps
- 配音: edge-tts (`zh-CN-XiaoxiaoNeural` 温暖女声, rate=-10%) ← 更新：Yunxi 情感不足
- 配乐: Wikimedia Commons 公共领域 (`Warm_Sunset_by_MusicLFiles.ogg`, volume=0.10)
- 字幕: SRT burn-in (FontSize=18, Outline=2)
- 手机 UI: perspective 透视变换合成 (Section 12.7 方案A)
- 最终文件: ~3.9MB / 30s

---

## 13. 后期合成管线

### 13.1 配音 — edge-tts

```bash
pip install edge-tts
python3 -c "
import asyncio, edge_tts
async def gen():
    tts = edge_tts.Communicate('你好世界', 'zh-CN-YunxiNeural', rate='-10%')
    await tts.save('output.mp3')
asyncio.run(gen())
"
```

推荐中文声音：
- `zh-CN-XiaoxiaoNeural` — 女声，**温暖**（面包房/餐饮/温情广告首选）
- `zh-CN-YunxiNeural` — 男声，叙事感强（适合新闻/理性广告，情感不足）
- 详见 Section 12.8 完整语音对比表

### 13.2 配乐 — Wikimedia Commons

无需 API key，直接 curl 下载：`curl -L -o bgm.ogg "https://upload.wikimedia.org/wikipedia/commons/..."`

### 13.3 最终合成 — ffmpeg 单次完成

```bash
ffmpeg -y \
  -f concat -safe 0 -i concat_list.txt \
  -i voice1.mp3 -i voice2.mp3 ... -i voice6.mp3 \
  -i bgm.ogg \
  -i phone_ui1.png -i phone_ui2.png -i phone_ui3.png \
  -filter_complex "
    [1:a]adelay=0|0,volume=1.3[a0];
    [2:a]adelay=5063|5063,volume=1.3[a1];...
    [7:a]atrim=0:30.375,volume=0.10,afade=in:d=3,afade=out:st=27:d=3[bgm];
    [a0][a1]...[bgm]amix=7:normalize=0[audio];
    [8:v]scale=200:340[ovl0];
    [0:v][ovl0]overlay=180:60:enable='between(t,5.063,10.125)'[v0];
    [v0]subtitles=script.srt:force_style='FontSize=18,...'[video]
  " \
  -map '[video]' -map '[audio]' \
  -c:v libx264 -crf 21 -c:a aac -b:a 128k -t 30.375 output.mp4
```

---

## 14. 更新记录

| 日期 | 更新内容 |
|------|---------|
| 2026-05-26 | 确认 fp8 safetensors → GGUF Q8_0 解决噪声问题 |
| 2026-05-27 | 新增 Section 12 (生产实战经验)、Section 13 (后期合成管线) |
| 2026-05-27 | 记录 base image 第一性原理、prompt 陷阱、手机 UI 合成方案 |
| 2026-05-27 | 更新 Section 8 节点配置为 GGUF 工作流、Section 9.4 节点模板 |
