# Wan + ComfyUI 脚本编排 — 排错决策树

> 当生成结果不达预期时，按症状索引查找排错路径。
> 以下所有条目均来自 GPU 服务器实测。

---

## 快速索引

| # | 症状 | 首检参数 | 大概率根因 |
|---|------|---------|-----------|
| 1 | 🔴 输出纯噪声/雪花 | 模型格式 | fp8 在 V100 上不兼容 |
| 2 | 🔴 二次生成卡死 GPU 100% | 进程 uptime | VRAM 碎片化，模型重载失败 |
| 3 | 🔴 ComfyUI LoadImage 不识别 | 文件路径 | 需要 API 上传而非文件复制 |
| 4 | 🔴 OOM | 分辨率、帧数 | 显存超限 |
| 5 | 🔴 nohup 日志无进度 | tqdm \r | stdout 缓冲，需要 -u flag |
| 6 | 🟡 运动扭曲 | motion cfg | 运动幅度过大或 prompt 冲突 |
| 7 | 🟡 人物面部分散/漂移 | faceid_weight | IP-Adapter 权重不够 |
| 8 | 🟡 prompt 不生效 | 语言/cfg | 中文 prompt 不稳定 |
| 9 | 🟡 视频短/无输出 | wait_dl timeout | VAE decode 后 VHS_VideoCombine 需时间 |
| 10 | 🟡 画质/质感不对 | prompt 细节 | 负 prompt 不够或正 prompt 缺少限定词 |

---

## V100 特有问题（先看这里！）

### #1: fp8 safetensors → 纯噪声输出 🔴

**现象**：KSampler 正常完成（有进度条），但输出视频完全是随机噪声/雪花，没有任何可辨识内容。

**根因**：V100 是 SM70 (Volta)，没有原生 fp8 tensor core。ComfyUI 的 fp8 manual_cast 在某些层（特别是 WanI2V 的 concat_cond / cross-attention）遗漏了转换，导致 fp8 权重直接参与 fp16 计算，产生垃圾输出。

**诊断**：看 ComfyUI 日志 `model weight dtype torch.float8_e4m3fn, manual cast: torch.float16` → 虽然写了 manual_cast，但实际不可靠。

**修复**：换 GGUF Q8_0 模型。`wan2.1-i2v-14b-480p-Q8_0.gguf` + `UnetLoaderGGUF` 节点。
- GGUF 在加载时做量化反量化，权重以 fp16 进入计算图
- 比 fp8 多 1GB 显存（17.4GB vs 15.6GB），但结果正确

**教训**：不要相信 ComfyUI 的 "manual cast: torch.float16" 日志——V100 上 fp8 就是不可靠。

### #2: VRAM 碎片化 → 二次生成卡死 🔴

**现象**：第一个 I2V 正常完成，第二个 I2V 提交后 GPU 100% 但 KSampler 永远停在 0/20，30+ 分钟无进度。pkill ComfyUI 重启后恢复正常。

**根因**：GGUF Q8_0 模型加载占用 17.4GB VRAM。第一个 sample 完成后，ComfyUI 释放了部分显存但留下了碎片。第二次 LoadModel 需要连续的 17.4GB 块，VRAM 有足够总量但无足够连续空间 → 加载永远挂起。

**诊断**：
```bash
# 看队列是否卡住
curl -s http://localhost:8188/queue | python3 -c "import sys,json; q=json.load(sys.stdin); print(len(q['queue_running']),'running')"
# GPU 100% 但 /tmp/comfyui_fresh.log 无 KSampler 进度条 → VRAM 碎片
```

**修复**：每个 sample 前重启 ComfyUI。
```python
def start_comfyui():
    subprocess.run(["pkill", "-f", "main.py.*--listen"], capture_output=True)
    time.sleep(3)
    proc = subprocess.Popen([...])  # 启动新实例
    # 等待 /system_stats 返回 200
```

**教训**：V100 + 大模型 (>15GB) = 必须单次运行模式。不要在同一 ComfyUI 实例上连续跑多个 I2V。

### #3: LoadImage 不识别文件 🟠

**现象**：通过 `scp` 把图片复制到 `ComfyUI/input/` 目录，workflow 报 "No image found"。

**根因**：ComfyUI 的 LoadImage 节点通过内部文件索引工作，不是简单的文件系统扫描。直接复制文件不会触发索引更新。

**修复**：通过 ComfyUI API 上传图片。
```bash
curl -s -F "image=@/path/to/image.png" -F "overwrite=true" \
  http://localhost:8188/upload/image
```

### #4: nohup 日志看不到 tqdm 进度条 🟡

**现象**：`nohup python main.py > /tmp/log 2>&1 &` 的日志文件里没有 KSampler 进度条。

**根因**：tqdm 使用 `\r`（回车）原地更新进度条，不输出 `\n`。Python stdout 在非 TTY 模式下全缓冲（默认 8192 字节），进度条从未达到缓冲区刷新阈值。

**修复**：启动 ComfyUI 时加 `-u` flag。
```bash
nohup venv/bin/python -u main.py --listen 0.0.0.0 --port 8188 > /tmp/log 2>&1 &
```

**诊断替代方案**（无需重启）：
```bash
# 直接查 GPU 利用率
nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader
# 查队列
curl -s http://localhost:8188/queue | python3 -c "import sys,json; print(json.load(sys.stdin)['queue_running'])"
```

---

## 按症状排错

### OOM（Out of Memory）

**诊断**：ComfyUI 报 CUDA OOM 或任务直接卡死。

**降级路径**（按推荐顺序）：
1. 降分辨率：832×480（当前甜点）
2. 减帧数：81 → 41 → 21
3. 用 GGUF 替代 fp8（GGUF 虽多占 1GB 但更稳定）
4. 减少条件控制节点
5. 确认没有其他进程占用 GPU

**V100 32GB 实测安全值**：

| 场景 | 模型 | 最大分辨率 | 最大帧数 | 峰值 VRAM |
|------|------|-----------|---------|-----------|
| WanI2V | GGUF Q8_0 14B | 832×480 | 81 | ~22.8 GB |
| WanI2V | fp8 e4m3fn 14B | — | — | 不可用（噪声） |

### 运动扭曲/不自然

**现象**：物体运动时出现拉伸、压缩、抖动、或画面元素错位。

**修复路径**：
1. 正 prompt 加运动限定词：`subtle`, `gentle`, `barely perceptible`, `slow`, `micro-movements only`
2. 负 prompt 加：`fast movement`, `distorted`, `warping`, `bending`, `camera shake`, `sudden`
3. 降低 cfg（6.0 → 5.5 → 5.0，降低对 prompt 的跟随强度）

**已验证的规律**：
- 人像动画（s4 vintage）：cfg=5.5, steps=12, "natural micro-movements only" → 效果稳定
- 产品旋转（s1 perfume）：cfg=6.5, steps=15, "smooth continuous slow motion" → 旋转流畅
- 空间漫游（s5 realestate）：cfg=7.0, steps=20, "single continuous smooth shot" → 透视稳定

### prompt 不生效

**现象**：prompt 写了但生成结果不遵循。

**V100 实测规律**：
- 中文 prompt 大部分被忽略 → 必须英文
- Wan 对 "氛围描述词" 敏感（"Blade Runner aesthetic", "Harry Potter living portrait aesthetic"）
- 负 prompt 对排除特定问题很有效（"Western face transformation" → 保持东方脸）
- 过长的 prompt 反而降低精度 → 精简到核心描述词

**Prompt 写作原则**（经 5 个 xianyu 场景验证）：
1. 第一句定基调：`Slow cinematic dolly forward...` / `Top-down view of...`
2. 中间堆具体细节：光线、材质、动作
3. 最后加风格锚定：`Blade Runner aesthetic, 4K`
4. 负 prompt 分两类：通用质量（watermark, blurry）+ 场景特化（flying cars, Western face）

### 人物面部漂移/错位

（待 IP-Adapter FaceID 实测后填充）

---

## 翻车实录

> 每条 = 一次真实踩坑。输入、参数、预期、实际、根因、修复。

### [2026-05-27] bakery I2V — fp8 模型输出纯噪声

**输入**：bakery_empty.png (832×480, AI 生成)
**参数**：`wan2.1_i2v_480p_14B_fp8_e4m3fn.safetensors`, UNETLoader (weight_dtype=default), uni_pc + simple, steps=15, cfg=6.0, L=33
**预期**：面包店室内缓慢推镜
**实际**：输出全是随机雪花噪点，完全无可辨识内容
**根因**：V100 SM70 无原生 fp8 tensor core。ComfyUI 的 manual_cast 机制在 WanI2V cross-attention 层（k_img/v_img 投影）遗漏转换，fp8 权重参与 fp16 matmul 产生垃圾。
**修复**：换 `wan2.1-i2v-14b-480p-Q8_0.gguf` + `UnetLoaderGGUF`。模型加载日志变为 `model weight dtype torch.float16, manual cast: None`。
**后续建议**：V100 上永远不要用 fp8 safetensors。GGUF Q8_0 是唯一的可靠选择。

### [2026-05-27] xianyu v2 — 连续生成时 s2 卡死

**输入**：s2_hotpot.png (832×480, SDXL 生成)
**参数**：GGUF Q8_0, euler+simple, steps=15, cfg=6.0, L=81。ComfyUI 实例自 5 月 26 日起运行。
**预期**：s1 完成后 s2 正常开始
**实际**：s1 正常完成（5.1s 视频），s2 提交后 GPU 100% 持续 48+ 分钟，KSampler 无进度。pkill ComfyUI 后同样的 workflow 立即正常运行。
**根因**：VRAM 碎片化。s1 的 GGUF 模型 (17.4GB) 卸载后留下碎片，s2 重新加载时无法分配连续显存块。
**修复**：改为 per-sample 重启模式。`run_one_shot.py` 每个 sample 前 pkill + 重启 ComfyUI。
**后续建议**：大模型 + V100 = 单次运行模式。接受 per-sample 重启的 ~30s 开销。

### [2026-05-27] xianyu v2 — s3 在 resume 脚本中卡死（双重 ComfyUI 实例）

**输入**：s3_cyberpunk.png
**参数**：GGUF Q8_0, euler+simple, steps=20, cfg=7.0, L=81
**预期**：s3 正常生成
**实际**：56+ 分钟无输出。排查发现两台 ComfyUI 实例同时监听 8188 端口（一台残留未清理）。
**根因**：前一次 `pkill` 可能未命中或新实例在旧实例完全退出前启动。请求被路由到旧实例（VRAM 碎片化）而非新实例。
**修复**：`pkill -f "main.py.*--listen"` → `sleep 3` → 确认端口释放 → 再启动新实例。
**后续建议**：start_comfyui() 中加端口占用检查。

### [2026-05-28] xianyu v1 → v2 — s1 香水液体像鱼子酱

**输入**：s1_perfume.png (v1, 香水瓶在深色大理石上)
**参数**：positive 含 "silky golden liquid smoothly flowing", negative 仅通用词
**预期**：丝滑金色液体在瓶内流动
**实际**：液体表面出现颗粒状纹理，像鱼子酱/鱼卵
**根因**：正 prompt 缺少液体质感限定词，负 prompt 缺少 "granular texture" 排除颗粒感。SDXL 生成的 base image 本身液体细节不够光滑。
**修复**：
1. Base image 重做：realvisXL v5, prompt 强调 "smooth glass, silky liquid, no texture on liquid surface"
2. 负 prompt 加：`granular texture, caviar, fish eggs, dots, cloudy glass, frosted glass, bubbles`
**后续建议**：产品展示场景——液体/玻璃/反射材质需要额外的负 prompt 约束来对抗 Wan 的纹理生成倾向。

### [2026-05-28] xianyu v1 → v2 — s4 老照片出现西方面孔

**输入**：s4_vintage.png (v1)
**参数**：positive 含 "portrait animation of a woman smiling softly", 无种族限定
**预期**：东方女性老照片动画
**实际**：生成的女性面孔偏西方面孔特征
**根因**：Wan 训练数据以西方人像为主，默认生成偏西方面孔。不加种族限定时容易被训练分布带偏。
**修复**：
1. Base image 重做：realvisXL v5 prompt 明确 "East Asian Chinese woman, 1990s Chinese family photo style, black hair"
2. 负 prompt 加：`Western face transformation, Caucasian features, blonde hair`
**后续建议**：任何人像生成都要在正负 prompt 中明确 ethnicity。

---

## 排查清单（V100 专用版）

翻车时按此顺序排查，不要跳步：

```
□ 1. 模型是 GGUF Q8_0 而非 fp8 safetensors？
□ 2. ComfyUI 是本次 sample 前新启动的？（非复用实例）
□ 3. 图片通过 API 上传？（非文件系统复制）
□ 4. sampler = euler（非 uni_pc）？
□ 5. scheduler = simple 或 sgm_uniform？
□ 6. model_type = FLOW（非 EPS）？
□ 7. shift = 8.0？
□ 8. 分辨率 ≤ 832×480？帧数 ≤ 81？
□ 9. prompt 全英文且无冲突描述？
□ 10. 负 prompt 包含通用质量词 + 场景特化排除？
□ 11. PyTorch = 2.5.1+cu121（非 2.6+ cu124）？
□ 12. GPU 除 ComfyUI 外无其他进程占用？
```

---

## 后制排错（ffmpeg 组装）

### #5: ffmpeg filter_complex "Invalid stream specifier: X" 🔴

**现象**：`Invalid stream specifier: cv.` 或类似，filter_complex 完全无法初始化。

**根因**：同一 filter pad label 被引用两次作为不同 chain 的输入。ffmpeg 不允许隐式 split——必须显式调用 `split` filter。

**错误写法**：
```
[cv]scale=720:1280:...[bg];
[cv]scale=720:-1:...[main];    ← 第二次引用 [cv]，报错！
```

**正确写法**：
```
[cv]split[cv_bg][cv_main];     ← 显式 split
[cv_bg]scale=720:1280:...[bg];
[cv_main]scale=720:-1:...[main];
```

### #6: 竖屏转换内容被裁切 🟡

**问题**：832×480 横屏转 720×1280 竖屏，主体被 crop 裁掉。

**解法**：blurred background fill（TikTok/Reels 标准做法）。

```
# 一层：放大到填满竖屏 → 模糊 → 作背景
[src]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=25:18[bg];
# 二层：宽度适配竖屏 → 保持原始比例 → 居中叠放
[src]scale=720:-1:flags=lanczos[main];
[bg][main]overlay=(W-w)/2:(H-h)/2[out]
```

### #7: 多镜 crossfade offset 计算 🟡

多镜头 xfade 转场时，`offset` 参数 = 前序镜头累计时长 - xfade 重叠时长。

```
# per_shot = 总时长 / 镜头数（含定格帧扩展）
offset = i * per_shot - XFADE_DURATION  # i 从 1 开始
```

## 多镜头生产管线（xianyu v3 实战）

### 完整流程

```
Base Image (SDXL) → I2V (Wan2.1 GGUF) → Multi-Shot Assembly (ffmpeg)

1. SDXL 生成每个镜头的 base image（832×480, 30s/shot）
2. Wan2.1 I2V 逐镜生成（per-sample ComfyUI 重启, ~87s/step）
3. ffmpeg 组装：
   - 每镜定格帧扩展（分配等长时间片）
   - 竖屏转换（blur fill）
   - crossfade 转场（0.7s）
   - 动画字幕（slide-down 标题, 金色定价, 片尾 CTA 卡）
   - BGM 混音（ffmpeg 合成 ambient pad）
```

### 15 镜时间估算（V100）

| 场景 | 镜头数 | 平均 steps | 单镜耗时 | 总耗时 |
|------|--------|-----------|---------|--------|
| s1 香水 | 4 | 15 | ~19 min | ~76 min |
| s2 火锅 | 4 | 15 | ~19 min | ~76 min |
| s3 赛博 | 4 | 20 | ~25 min | ~100 min |
| s4 照片 | 4 | 12 | ~15 min | ~60 min |
| s5 房产 | 4 | 20 | ~25 min | ~100 min |
| **总计** | **20** | | | **~7 hours** |

### 片头片尾设计

- 片头 (0-2s): 标题 slide-down + 副标题 fade-in
- 片中 (2s-倒数3s): 内容 + 底部金色定价条 + URL
- 片尾 (最后3s): 中央大字 CTA 卡片 + 黑底金字 `闲鱼搜索：XXX`
```
