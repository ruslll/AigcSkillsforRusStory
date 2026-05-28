# AIGC 团队迁移指南

> 换服务器只需 4 步：装环境 → 下模型 → 装 Skill → 开始生产

---

## 第一步：安装 ComfyUI

```bash
git clone https://github.com/comfyanonymous/ComfyUI.git ~/aigc_agent/comfyui
cd ~/aigc_agent/comfyui
python3 -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
```

**关键约束**：
- PyTorch 必须 2.5.1+cu121（V100 SM70 兼容）
- 不要升 PyTorch 2.6+（移除 SM70 支持）
- 不要装 flash_attn（V100 不支持）

### 必需自定义节点

```bash
cd ~/aigc_agent/comfyui/custom_nodes
git clone https://github.com/city96/ComfyUI-GGUF.git
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git
```

### 验证 GPU

```bash
~/aigc_agent/comfyui/venv/bin/python3 -c "
import torch
print(torch.cuda.get_device_capability(0))  # 应输出 (7, 0)
t = torch.randn(1).cuda()
print('CUDA OK')
"
```

---

## 第二步：下载模型

### I2V 模型（必需）

| 模型 | 文件 | 大小 | 路径 |
|------|------|------|------|
| Wan2.1 I2V GGUF | `wan2.1-i2v-14b-480p-Q8_0.gguf` | 18.1 GB | `models/diffusion_models/` |
| T5 编码器 | `umt5_xxl_fp16.safetensors` | ~11 GB | `models/text_encoders/` |
| VAE | `wan_2.1_vae.safetensors` | ~242 MB | `models/vae/` |

**下载源**：HuggingFace `Wan-AI/Wan2.1-I2V-14B-480P-GGUF` 或 ModelScope

### SDXL 模型（Base Image 用）

| 模型 | 文件 | 路径 |
|------|------|------|
| RealVisXL v5 | `realvisxlV50_v50Bakedvae.safetensors` | `models/checkpoints/` |

**下载源**：CivitAI 或 HuggingFace `SG161222/RealVisXL_V5.0`

### 可选模型

| 模型 | 用途 |
|------|------|
| `clip_vision_h.safetensors` | CLIP Vision（I2V 增强，非必需） |
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | 更小的 T5（6GB vs 11GB） |

---

## 第三步：安装 Skill

```bash
# 从备份恢复（在 Claude Code 会话中）
cp -r /path/to/backup/AigcSkills/* ~/.claude/skills/

# 验证
ls ~/.claude/skills/aigc-* ~/.claude/skills/scriptwriter \
   ~/.claude/skills/wan2.1-aigc-expert ~/.claude/skills/wan-comfyui-recipes
```

6 个 Skill 即可覆盖全链路。

---

## 第四步：安装依赖工具

```bash
# 配音
pip install edge-tts

# 字体（中文字幕必须）
sudo apt install fonts-noto-cjk

# 验证 ffmpeg
ffmpeg -version | head -1  # 应 >= 6.0
```

---

## 生产环境配置

### 目录结构

```bash
mkdir -p ~/xianyu_samples/{01_base_images,02_video_clips,03_final/{v3,v3_multishot,master}}
mkdir -p ~/降噪_PRDs
```

### SSH 别名

```bash
# ~/.ssh/config
Host gpu
  HostName 122.226.67.122
  Port 40022
  User rusliu
```

### 环境变量

```bash
# ComfyUI 启动
cd ~/aigc_agent/comfyui
venv/bin/python -u main.py --listen 0.0.0.0 --port 8188

# 多 GPU（可选）
CUDA_VISIBLE_DEVICES=1 venv/bin/python -u main.py \
  --listen 0.0.0.0 --port 8189 \
  --database-url sqlite:////tmp/comfyui_gpu1.db
```

---

## 快速生产流程

```bash
# 1. 生成 base image
ssh gpu "cd ~/xianyu_samples && venv/bin/python3 gen_base_v3_multishot.py"

# 2. 批量 I2V（后台，~6h）
ssh gpu "cd ~/xianyu_samples && nohup venv/bin/python3 -u gen_i2v_multishot.py > /tmp/log 2>&1 &"

# 3. 下载 + 组装（本地）
scp gpu:~/xianyu_samples/02_video_clips/*.mp4 ~/xianyu_samples/02_video_clips/
python3 assemble_multishot_v2.py
python3 assemble_master_reel.py
```

---

## 已知兼容性问题

| 问题 | 表现 | 处理 |
|------|------|------|
| PyTorch 版本错误 | `no kernel image available` | 降级到 2.5.1+cu121 |
| fp8 模型 | 输出纯噪声 | 换 GGUF Q8_0 |
| VRAM 碎片 | 二次生成卡死 | per-sample 重启 |
| ComfyUI DB 锁 | 多实例冲突 | 不同 `--database-url` |
| flash_attn 导入 | 启动报错 | 忽略（V100 不可用） |
