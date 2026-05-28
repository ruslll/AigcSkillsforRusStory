---
name: aigc-batch
description: >
  GPU 批量调度器 — 标准化 Wan2.1 I2V 批量生成。per-sample ComfyUI 重启模式，
  配置驱动（YAML/JSON），支持多 GPU 并行、进度监控、失败重试、噪声检测。
  触发词：批量生成、I2V 批处理、GPU 调度、跑视频、批量渲染。
---

# GPU 批量调度器 — Batch Scheduler

## 核心原则

**V100 + GGUF Q8_0 = 必须 per-sample 重启 ComfyUI。** 不做持续复用模式。

## 标准工作流

```
for each shot:
  1. pkill comfyui → sleep 3
  2. start comfyui (venv/bin/python -u main.py --listen 0.0.0.0 --port 8188)
  3. wait for /system_stats 200
  4. curl upload image → queue prompt → wait_dl (2400s timeout)
  5. pkill comfyui → sleep 3
```

## 配置格式（shot_spec.json）

```json
{
  "model": "wan2.1-i2v-14b-480p-Q8_0.gguf",
  "clip": "umt5_xxl_fp16.safetensors",
  "vae": "wan_2.1_vae.safetensors",
  "width": 832, "height": 480, "length": 81,
  "sampler": "euler", "scheduler": "simple", "shift": 8.0,
  "comfyui_dir": "/home/rusliu/aigc_agent/comfyui",
  "output_dir": "/home/rusliu/xianyu_samples/02_video_clips",
  "input_dir": "/home/rusliu/xianyu_samples/01_base_images",
  "shots": [
    {
      "name": "s1_shot2_closeup",
      "image": "s1_shot2_closeup.png",
      "positive": "Extreme macro close-up...",
      "negative_extra": "scratch, fingerprint...",
      "steps": 15, "cfg": 6.5, "seed": 53
    }
  ]
}
```

## 参数参考（按场景类型）

| 场景类型 | steps | cfg | 特殊要求 |
|---------|-------|-----|---------|
| 产品展示 | 15 | 6.5 | 负 prompt 加材质限定（granular, caviar, cloudy） |
| 餐饮美食 | 15 | 6.0 | 负 prompt 加雾气限定（fog, haze, heavy smoke） |
| 空镜/环境 | 20 | 7.0 | steps 要高，保持空间透视稳定 |
| 人物微动 | 12 | 5.5 | 负 prompt 加 ethnicity 限定（Western face transformation） |
| 室内漫游 | 20 | 7.0 | 负 prompt 加透视限定（walls warping, fisheye） |

## 通用 Negative Prompt

```
"low quality, blurry, distorted, ugly, watermark, text, letters, characters,
static, still image, jpeg artifacts, oversaturated, cartoon, painting,
jump cut, abrupt transition, camera shake, teleporting objects"
```

## 工作流 JSON 模板（GGUF）

```python
{
    "1": {"inputs": {"unet_name": UNET}, "class_type": "UnetLoaderGGUF"},
    "2": {"inputs": {"clip_name": CLIP, "type": "wan"}, "class_type": "CLIPLoader"},
    "4": {"inputs": {"image": image_file}, "class_type": "LoadImage"},
    "6": {"inputs": {"text": positive, "clip": ["2", 0]}, "class_type": "CLIPTextEncode"},
    "7": {"inputs": {"text": negative, "clip": ["2", 0]}, "class_type": "CLIPTextEncode"},
    "8": {"inputs": {"model": ["1", 0], "shift": 8.0}, "class_type": "ModelSamplingSD3"},
    "9": {"inputs": {
        "positive": ["6", 0], "negative": ["7", 0], "vae": ["13", 0],
        "width": 832, "height": 480, "length": 81, "batch_size": 1,
        "start_image": ["4", 0],
    }, "class_type": "WanImageToVideo"},
    "10": {"inputs": {
        "model": ["8", 0], "positive": ["9", 0], "negative": ["9", 1],
        "latent_image": ["9", 2], "seed": seed, "steps": steps,
        "cfg": cfg, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0,
    }, "class_type": "KSampler"},
    "13": {"inputs": {"vae_name": VAE}, "class_type": "VAELoader"},
    "11": {"inputs": {"samples": ["10", 0], "vae": ["13", 0]}, "class_type": "VAEDecode"},
    "12": {"inputs": {
        "images": ["11", 0], "frame_rate": 16.0, "loop_count": 0,
        "filename_prefix": prefix, "format": "video/h264-mp4",
        "pix_fmt": "yuv420p", "crf": 19, "save_metadata": True,
        "trim_to_audio": False, "pingpong": False, "save_output": True,
    }, "class_type": "VHS_VideoCombine"},
}
```

## 图像上传

**必须通过 API 上传**，文件系统复制无效：
```bash
curl -s -F "image=@/path/to/image.png" -F "overwrite=true" \
  http://localhost:8188/upload/image
```

## 进度监控

### 检查队列状态
```bash
curl -s http://localhost:8188/queue | python3 -c "
import sys,json; q=json.load(sys.stdin)
print(f'running: {len(q[\"queue_running\"])}, pending: {len(q[\"queue_pending\"])}')"
```

### 检查 KSampler 进度
```bash
grep -E 's/it' /tmp/comfyui_fresh.log | tail -1
```

### 检查 GPU 利用率
```bash
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader
```

## 时间估算（V100, GGUF Q8_0, L=81）

| steps | 单步时间 | 总时间（含重启） |
|-------|---------|----------------|
| 12 | ~87s | ~18 min |
| 15 | ~87s | ~23 min |
| 20 | ~87s | ~30 min |

## 质量检查（每镜输出后）

```python
# 噪声检测
import subprocess, json
r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries",
    "format=duration,size", "-of", "json", video_path],
    capture_output=True, text=True)
info = json.loads(r.stdout)["format"]
duration = float(info["duration"])
size_kb = int(info["size"]) / 1024

# 健康指标
assert duration > 3.0, f"Suspiciously short: {duration}s"
assert size_kb > 200, f"Suspiciously small: {size_kb}KB"
```

## 错误处理

| 症状 | 根因 | 处理 |
|------|------|------|
| KSampler 停在 0/20 超 10min | VRAM 碎片化 | pkill 重启，重试该 shot |
| 输出文件 < 100KB | 生成失败/空输出 | 标记 FAILED，重试 |
| ComfyUI 启动超 60s | 端口占用/旧进程残留 | pkill -9，sleep 5，重试 |
| prompt 返回空 | ComfyUI 未就绪 | 等待 + 重试 queue |

## 多 GPU 并行

服务器有 4× V100。用 `CUDA_VISIBLE_DEVICES` 隔离：
```bash
# GPU 0（默认，port 8188）
venv/bin/python main.py --listen 0.0.0.0 --port 8188

# GPU 1（port 8189）— 需独立 database
CUDA_VISIBLE_DEVICES=1 venv/bin/python main.py \
  --listen 0.0.0.0 --port 8189 \
  --database-url sqlite:////tmp/comfyui_gpu1.db
```

**注意**：不同 ComfyUI 实例必须用不同 `--database-url` 避免 SQLite 锁冲突。
