---
name: aigc-post
description: >
  AIGC 后期制作工具 — 统一后制管线。封装 ffmpeg 竖屏转换、字幕动画、BGM 合成、
  crossfade 多镜组装、定格帧扩展、片头片尾卡。输入视频+配音→输出发布版。
  触发词：后期、组装、合成、字幕、竖屏、BGM、master reel、成片。
---

# AIGC 后期制作 — Post-Production Skill

## 功能矩阵

| 功能 | 用途 | 核心参数 |
|------|------|---------|
| 竖屏转换 | 16:9→9:16，blur fill | 720×1280, boxblur=25:18 |
| 定格帧扩展 | 短 I2V 适配长配音 | freeze_start(1s) + video + freeze_end(loop) |
| 字幕动画 | 标题 slide-down、定价条、片尾 CTA | drawtext + if() 表达式 |
| BGM 合成 | ffmpeg 噪声合成 ambient pad | anoisesrc pink + lowpass + aecho |
| 多镜 crossfade | 多镜头叙事拼接 | xfade=fade, 0.7s |
| 片头片尾 | 品牌标题卡 + CTA | color 背景 + drawtext |
| Master Reel | 多场景合一总展示片 | 场景间 crossfade + 标签 |

---

## 竖屏转换（Vertical 9:16）

输入 832×480 横屏 → 输出 720×1280 竖屏。

### Filter 模板

```
[src]split[bg_src][main_src];
[bg_src]scale=720:1280:force_original_aspect_ratio=increase,
  crop=720:1280,boxblur=25:18[bg];
[main_src]scale=720:-1:flags=lanczos[main];
[bg][main]overlay=(W-w)/2:(H-h)/2[out]
```

**关键坑**：必须用 `split` filter 显式分流，不能两次引用同一个 pad label，否则报 `Invalid stream specifier`。

---

## 定格帧扩展（Freeze-Frame Extend）

短 I2V 视频（5s）适配长配音（30s）。

### Filter 模板

```
[0:v]trim=0:1,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.3[fs];
[0:v]trim=1:{vdur+1},setpts=PTS-STARTPTS[body];
[0:v]trim={vdur}:{vdur+1},setpts=PTS-STARTPTS,
  loop=-1:1,trim=0:{freeze_end},setpts=PTS-STARTPTS[fe];
[fs][body][fe]concat=n=3:v=1:a=0[cv]
```

- `freeze_end` = 总音频时长 - 视频时长 - 1.0（最少 1.0s）
- 第一帧定格（1s）→ 视频播放 → 最后帧循环填满

---

## 字幕动画系统

### 字体层次

| 用途 | 字体 | 大小 |
|------|------|------|
| 主标题 | NotoSansCJK-Black | 42px |
| 副标题 | NotoSansCJK-Medium | 20px |
| 定价/目标 | NotoSansCJK-Medium | 16px |
| URL 提示 | NotoSansCJK-Medium | 15px |
| 片尾 CTA | NotoSerifCJK-Bold | 28px |

### 动画模式

**标题 Slide-Down**（0.8s 入场）：
```
y=if(lt(t,0.8),-60,if(lt(t,1.4),-60+(t-0.8)*233,80))
```

**副标题 Fade-In**（1.0s 入场）：
```
y=if(lt(t,1.2),140,if(lt(t,1.7),140+(t-1.2)*20,130))
```

**定价条**（2.0s 入场，adur-3 退场）：
```
enable='between(t,2.0,{adur-3})'
```

**片尾 CTA 大卡**（最后 3s）：
```
enable='between(t,{adur-3},{adur})'
fontsize=28, color=#FFD700@0.95, box=1:boxcolor=black@0.5:boxborderw=20
```

### 品牌色规范

| 元素 | 颜色 | 透明度 |
|------|------|--------|
| 标题文字 | white | @0.93 |
| 定价/卖点 | #FFD700 (金) | @0.92 |
| URL/CTA | white / #FFD700 | @0.72 / @0.95 |
| 顶部金线 | #FFD700 | @0.5 |
| 背景黑框 | black | @0.35 |
| 文字阴影 | black | @0.5 |

**金线代码**：
```
drawbox=x=0:y=0:w=720:h=4:color=#FFD700@0.5:t=fill
```

---

## BGM 生成

ffmpeg 合成 ambient pad（无版权）：
```
anoisesrc=d={dur+2}:c=pink:a=0.3,
lowpass=f=350,
volume={vol},
aecho=0.8:0.7:40:0.3,
aecho=0.8:0.7:80:0.2,
afade=t=in:d=1.5,
afade=t=out:st={dur-1}:d=2
```

| mood | volume | 适用场景 |
|------|--------|---------|
| ambient | 0.04 | 通用 |
| warm | 0.05 | 美食、人物、温情 |
| bright | 0.035 | 产品展示、房产 |
| dark | 0.045 | 赛博朋克、科技感 |

### 混音比例

```
voice: 1.0
bgm: 0.22 → amix weights: 1.0 0.28
```

---

## 多镜 Crossfade

### 时间分配

每镜分配等长时间片（含定格帧扩展）：
```
per_shot = adur / n
segment_len = video_dur + 2.0 + extra_freeze
```

### Crossfade Offset 计算

```
offset_i = sum(segment_len[0..i-1]) - XFADE_DURATION
XFADE_DURATION = 0.7s
```

### Filter

```
[{prev}][prep{i}]xfade=transition=fade:duration=0.7:offset={offset}[xfade{i}];
```

---

## 片头片尾

### 片头标题卡（4s）

```
color=c=0x0a0a0a:s=720x1280:d=4 + drawtext 两层标题
fade=t=in:d=0.5, fade=t=out:st=3.2:d=0.8
```

### 片尾 CTA 卡（5s）

```
color=c=0x0a0a0a:s=720x1280:d=5 + drawtext 三层（标题+搜索词+服务列表）
fade=t=in:d=0.5
```

---

## ffmpeg 命令结构（完整模板）

```bash
ffmpeg -y \
  -stream_loop 1 -i shot1.mp4 \
  -stream_loop 1 -i shot2.mp4 \
  ... \
  -i voice.mp3 \
  -i bgm.m4a \
  -filter_complex_script filter.txt \
  -map "[vout]" -map "[aout]" \
  -t {audio_duration} \
  -c:v libx264 -preset fast -crf 20 \
  -pix_fmt yuv420p \
  -c:a aac -b:a 128k -ar 48000 \
  output.mp4
```

**注意事项**：
- 不要加 `-shortest`（会被 BGM 提前截断），只用 `-t` 控制时长
- 视频输入加 `-stream_loop 1` 保证无限循环
- 音频采样率统一 48000Hz
- filter_complex 用 script 文件避免 shell/Python 转义问题
