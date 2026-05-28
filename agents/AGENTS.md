# AIGC Agent 团队配置

> 每个 Agent 的 Prompt 模板 + 调用方式
> 换服务器后只需：装 ComfyUI → 下模型 → 装 skill → 调 Agent

---

## Agent 1：编剧（Scriptwriter）

**职责**：生成短剧广告剧本和完整分镜脚本

**调用方式**：
```
Agent(
  subagent_type="claude",
  description="短剧广告剧本创作",
  prompt="你是短剧广告编剧（skill: /home/rus/.claude/skills/scriptwriter/SKILL.md）。
  先完整阅读 SKILL.md。
  
  任务：从以下产品中选 N 个，各写一个 30-60s 的短剧广告剧本。
  [产品列表]
  
  要求：严格执行三层结构，产品是故事道具不是广告主角，输出完整分镜表格。"
)
```

**已验证产出**：《同一首歌》《杯底的字》《手知道》《降噪》5 集

---

## Agent 2：视觉导演（Visual Director）

**职责**：Base image 生成 + 视觉方案

**调用方式**：直接执行 Python 脚本
```
ssh gpu "cd ~/xianyu_samples && ~/aigc_agent/comfyui/venv/bin/python3 -u gen_base_v3_multishot.py"
```

**依赖**：ComfyUI + RealVisXL v5 + SDXL workflow

---

## Agent 3：批量渲染师（Batch Renderer）

**职责**：15-20 镜 I2V 批量生成，per-sample 重启

**调用方式**：
```
ssh gpu "cd ~/xianyu_samples && nohup ~/aigc_agent/comfyui/venv/bin/python3 -u gen_i2v_multishot.py > /tmp/log 2>&1 &"
```

**依赖**：ComfyUI + Wan2.1 GGUF Q8_0 + wan2.1-aigc-expert skill

**关键参数**：
- 832×480, L=81, euler+simple, shift=8.0
- 人物: steps=12, cfg=5.5
- 产品: steps=15, cfg=6.5
- 环境: steps=20, cfg=7.0

---

## Agent 4：后期导演（Post Director）

**职责**：视频组装（单镜/多镜/总展示片）

**调用方式**：
```
python3 /tmp/assemble_v3.py              # 单镜竖屏版
python3 /tmp/assemble_multishot_v2.py    # 多镜 crossfade 版
python3 /tmp/assemble_master_reel.py     # 总展示片
```

**依赖**：ffmpeg 6.1.1 + NotoSansCJK 字体 + aigc-post skill

---

## Agent 5：制片人（Producer）

**职责**：项目门控检核 + 进度追踪 + 全链路调度

**调用方式**：通过 `aigc-producer` skill 指导，用 TodoWrite + Cron 驱动

**调度逻辑**：
```
if Gate 0 未完成:
    调用 scriptwriter agent 出剧本
elif Gate 1 未完成:
    执行 gen_base_v3_multishot.py
elif Gate 2 未完成:
    执行 gen_i2v_multishot.py（后台），Cron 监控进度
elif Gate 3 未完成:
    执行 assemble_multishot_v2.py → assemble_master_reel.py
else:
    人工终审 → 发布
```
