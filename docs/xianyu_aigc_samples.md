# 闲鱼 AIGC 视频样片 — ComfyUI + Wan2.1 I2V 生产参数

> 硬件: 4× Tesla V100 32GB | 模型: wan2.1-i2v-14b-480p-Q8_0.gguf
> 更新: 2026-05-28 v2 — 深化脚本 + 口播 + BGM + 目标客户

---

## 服务定位

> 「不用寄样品，一张图就能做」— AI 视频生成服务

我们帮谁做视频？
- **电商卖家**：产品展示视频，替代昂贵的实物拍摄
- **餐饮老板**：菜品宣传视频，不用请摄影师布光布景
- **创作者/UP主**：素材空镜、转场、氛围画面
- **个人用户**：老照片动起来、纪念日礼物

AI 成本是实体拍摄的 1/20，24 小时出片。

---

## 通用配置（5 个样片共用）

| 组件 | 节点 | 值 |
|------|------|-----|
| 主模型 | UnetLoaderGGUF | `wan2.1-i2v-14b-480p-Q8_0.gguf` |
| VAE | VAELoader | `wan_2.1_vae.safetensors` |
| Text Encoder | CLIPLoader (type=wan) | `umt5_xxl_fp16.safetensors` |
| Shift | ModelSamplingSD3 | 8.0 |
| 采样器 | KSampler | euler + simple |
| 分辨率 | — | 832×480 |
| 帧率 | VHS_VideoCombine | 16 fps |
| 编码 | VHS_VideoCombine | h264, CRF=19 |
| 配音 | edge-tts | zh-CN-XiaoxiaoNeural, rate=-10% |
| BGM | 轻量背景音乐 | 音量 0.08-0.12 |

### 通用 Negative

```
low quality, blurry, distorted, ugly, watermark, text, letters, characters,
static, still image, jpeg artifacts, oversaturated, cartoon, painting,
jump cut, abrupt transition, camera shake, teleporting objects
```

---

## 样片 1：电商产品展示 —「你的产品，值得被看见」

**目标客户**: 淘宝/拼多多/闲鱼卖家（香水、美妆、3C、饰品、珠宝）
**卖点**: 不用寄样品，一张产品图，AI 生成专业级旋转展示视频
**定价参考**: 30-50/条

### 口播文案（旁白）

```
还在花几千块拍产品视频？现在一张产品图就够了。
AI 自动生成 360 度旋转展示，光影、质感、粒子特效，
全部自动完成。不用打光，不用布景，不用寄样品。
淘宝主图视频、闲鱼展示、跨境独立站，一条视频全平台通用。
省下的拍摄预算，都是利润。
```

### Base Image 修复要点

- **核心问题**: 上一版液体呈"鱼子酱颗粒感"，缺少玻璃折射的通透感
- **修复方向**: 强调 "smooth glass refraction, silk-like golden liquid, no granular texture"
- **香水瓶要圆润精致**，不是粗糙的方瓶

### Base Image（SDXL）

```
Positive:
elegant perfume bottle with smooth curved glass, faceted crystal stopper,
silky golden liquid inside with gentle flowing viscosity, NOT granular,
single dramatic spotlight creating clean caustic light patterns through glass,
dark grey marble pedestal, pitch black studio background,
luxury product photography, glass refraction caustics, polished surface highlights,
8K, sharp focus, commercial lighting, minimalist composition

Negative:
text, letters, watermark, logo, busy background, multiple bottles,
granular texture, bubbles, particles inside liquid, cloudy glass,
frosted glass, rough surface, fish eggs, caviar, grain, beads, dots
```

### I2V

| Steps | CFG | Length | Shift |
|-------|-----|--------|-------|
| 15 | 6.5 | 49 (~3s) | 8.0 |

```
Positive:
A luxury perfume bottle slowly rotating clockwise on a dark marble surface,
silky golden liquid smoothly flowing inside the glass, subtle light caustics
shifting across the faceted crystal stopper, a few tiny golden particles
floating gently upward, soft spotlight creating elegant edge highlights,
smooth continuous slow motion, cinematic product commercial,
single continuous shot, 4K quality

Negative (追加):
fast rotation, sudden movement, objects appearing or disappearing,
multiple bottles, background change, harsh glare, granular texture in liquid,
bubbles, cloudy glass, frosted glass
```

### 后期处理

- 首帧静置 1s → 旋转展示 3s → 末帧 freeze + logo 淡入
- BGM: 轻奢感钢琴/弦乐，音量 0.10

---

## 样片 2：餐饮美食 —「让顾客隔着屏幕闻到香味」

**目标客户**: 餐厅老板、奶茶店、外卖商家、火锅店、烘焙坊
**卖点**: 不用请摄影师，AI 生成食欲感满分的菜品视频
**定价参考**: 50-100/条

### 口播文案（旁白）

```
餐饮老板们，别再拍那种暗沉沉的菜品照片了。
你的火锅、你的奶茶、你的面包，值得被拍得更诱人。
AI 美食视频，热腾腾的蒸汽，翻滚的红油，融化的芝士，
每一帧都让人想立刻下单。一条视频，美团、大众点评、小红书三端通用。
让顾客隔着屏幕都能闻到香味。
```

### Base Image（SDXL）

```
Positive:
steaming hotpot with rich red chili oil broth bubbling, fresh meat slices
and green vegetables artistically arranged, top-down overhead view,
thin delicate steam wisps rising, bright warm lighting making the chili oil
glossy and appetizing, professional food cinematography, 8K,
shallow depth of field at edges, vibrant red and green colors

Negative:
text, watermark, logo, people, hands, chopsticks in frame,
plate edges, messy scattered food, cold congealed oil, dull gray colors,
heavy thick fog, smoke, haze, dark shadows, burnt food, empty pot
```

### I2V

| Steps | CFG | Length | Shift |
|-------|-----|--------|-------|
| 15 | 6.0 | 49 (~3s) | 8.0 |

```
Positive:
Top-down view of a boiling hotpot, red chili oil broth bubbling vigorously
in the center, thin elegant wisps of steam rising vertically,
fresh meat slices slowly warming and changing color in the broth,
chili peppers gently drifting on the surface, glossy oil shimmering
with appetizing highlights, slow motion food cinematography,
warm golden lighting, single continuous shot, 4K

Negative (追加):
fog, haze, heavy smoke, mist filling the frame, whole room visible,
dark lighting, cold blue tones, raw frozen meat, completely empty pot,
steam covering the entire image, overcooked food
```

### 关键注意

- steam 轻描淡写就好，negative 必须加 `fog, haze, heavy smoke`
- 雾气过重 → CFG 降到 5.0，重新生成

---

## 样片 3：赛博朋克空镜 —「不挑场景，AI 什么都能做」

**目标客户**: B站/抖音/小红书 up 主、VJ、活动公司
**卖点**: 赛博朋克到日系小清新，什么风格都能做。按素材包卖
**定价参考**: 20-40/条，60-100/素材包（3-5 条）

### 口播文案（旁白）

```
做视频最怕什么——空镜不够用。
AI 生成空镜素材，赛博朋克、日系街道、森林小屋，
任何风格任何场景，我们都能做。
不再用千篇一律的素材网站，你的视频配得上独特的画面。
一条起做，打包更便宜。UP 主们，你的下一个爆款就差这一组空镜。
```

### Base Image（SDXL）

```
Positive:
cyberpunk city street after rain at night, wet asphalt reflecting
pink and cyan neon signs, tall futuristic skyscrapers with holographic
advertisements in Japanese and Chinese, Blade Runner 2049 aesthetic,
shallow puddles on the ground mirroring neon lights, atmospheric haze
at street level, cinematic wide composition, 8K, purple and teal palette

Negative:
text, readable letters, legible words, watermark, people, cars, vehicles,
daylight, natural blue sky, green trees, rural buildings, old architecture,
sunny weather, clean dry street
```

### I2V

| Steps | CFG | Length | Shift |
|-------|-----|--------|-------|
| 20 | 7.0 | 81 (~5s) | 8.0 |

```
Positive:
Slow cinematic dolly forward through a wet cyberpunk alley at night,
pink and cyan neon lights reflecting in puddles on the ground,
light rain drizzle creating ripples on water surface,
holographic signs on distant buildings flickering gently,
atmospheric mist floating at knee level, steam vents from street grates,
smooth steady camera push-in, Blade Runner aesthetic, 4K

Negative (追加):
camera shake, handheld jitter, people appearing suddenly, flying cars,
daylight, natural sky, green plants, clean dry street, vehicles passing,
sudden scene change, fast motion
```

### 后期处理

- 末帧 fade to black → up 主直接接自己内容
- 出 2-3 个变体打包卖（不同色调/角度）

---

## 样片 4：老照片复活 —「让回忆动起来」

**目标客户**: 个人定制（情侣纪念、生日礼物、宠物、家人老照片）
**卖点**: 传播性最强，买家大概率发朋友圈 → 带来自然流量
**定价参考**: 50-80/条

### 口播文案（旁白）

```
你家有没有那种老照片——爷爷奶奶年轻时候的，孩子刚学会走路的，
或者那张再也回不去的合影。
现在，AI 能让老照片动起来。风吹头发，眼神流转，微笑眨眼，
就像哈利波特的魔法照片一样。送给爸妈当生日礼物，
比什么保健品都让他们开心。
一张照片，一段回忆，一份最特别的礼物。
```

### Base Image 修复要点

- **核心问题**: 上一版是西方人面孔，不适用于中国市场的样片
- **修复方向**: 东方年轻女性，温婉自然，1990s 中国家庭照片风格
- 关键词: `Chinese`, `East Asian`, `Asian woman`, `1990s Chinese family photo`

### Base Image（SDXL）

```
Positive:
vintage color photograph of a young East Asian Chinese woman smiling warmly,
1990s Chinese family photo style, shoulder-length black hair,
soft afternoon sunlight through window, warm slightly faded colors,
shallow depth of field, portrait orientation, shoulders up,
natural candid expression, analog film aesthetic, subtle film grain,
wearing simple white blouse, home interior background softly blurred

Negative:
text, watermark, modern smartphone, selfie angle, studio lighting,
artificial heavy makeup, Western face, Caucasian, blonde hair,
blue eyes, double eyelids surgery look, beauty filter, AI generated look,
plastic skin texture, unnatural skin smoothing
```

### I2V

| Steps | CFG | Length | Shift |
|-------|-----|--------|-------|
| 12 | 5.5 | 33 (~2s) | 8.0 |

```
Positive:
Gentle portrait animation of an East Asian woman smiling softly,
subtle natural eye blink, a few strands of black hair moving gently
in a barely perceptible breeze, warm afternoon sunlight shifting
very subtly across her face, background curtains swaying slightly,
natural micro-movements only, photorealistic, nostalgic warm atmosphere,
Harry Potter living portrait aesthetic, single continuous shot,
not dramatic just barely alive, 4K

Negative (追加):
fast movement, head turning, body swaying, walking, hand gestures,
mouth opening to speak, exaggerated facial expression, face morphing,
identity change, unnatural face distortion, background completely changing,
camera zoom in or out, Western face transformation
```

### 关键注意

- **低 steps + 低 CFG** 压低运动幅度，防止 uncanny valley
- 人脸变形 → steps 再降到 10，CFG 降到 5.0
- 多次生成挑最好的——这个客户最敏感

---

## 样片 5：房产室内漫游 —「把空间变成体验」

**目标客户**: 房产中介、民宿房东、装修公司、酒店
**卖点**: 没装修完也能出效果视频，省去实地拍摄成本
**定价参考**: 80-150/条（含多镜头拼接）

### 口播文案（旁白）

```
中介朋友们，还在用广角畸变的手机照片带客户看房吗？
AI 室内漫游视频，温暖阳光穿过落地窗，纱帘轻轻飘动，
绿植微微摇曳——客户还没到现场，就已经想住进来了。
一张效果图，我们帮你生成电影级的空间漫游视频。
未完工的毛坯房也能做，民宿上线前的预热利器。
让空间自己说话，让客户自己心动。
```

### Base Image（SDXL）

```
Positive:
bright modern living room interior, warm golden sunlight streaming through
large floor-to-ceiling windows, sheer white curtains, minimalist Scandinavian
furniture with warm wood accents, light oak flooring, indoor monstera plant
in ceramic pot, clean white walls with one abstract art print,
airy and spacious feel, real estate photography style, wide angle view,
professional interior design magazine shot, 8K, inviting atmosphere

Negative:
text, watermark, people, pets, clutter on surfaces, mess,
dark heavy shadows, cold blue lighting, old-fashioned furniture,
damaged walls, visible electrical cables, ceiling visible at top edge,
fisheye distortion, HDR oversaturated look
```

### I2V

| Steps | CFG | Length | Shift |
|-------|-----|--------|-------|
| 20 | 7.0 | 81 (~5s) | 8.0 |

```
Positive:
Smooth cinematic dolly-in through a bright modern living room,
warm sunlight streaming through large windows creating light beams,
sheer white curtains gently swaying in a subtle breeze,
monstera plant leaves subtly moving, camera slowly pushing forward
toward the window view, dust motes floating in sunbeams,
warm and airy residential atmosphere, real estate walkthrough cinematography,
single continuous smooth shot, 4K

Negative (追加):
camera shake, handheld bouncing, furniture moving or changing position,
walls warping or bending, people or pets appearing, dark shadows expanding,
cold blue lighting replacing warm tones, ceiling coming into view,
distorted perspective, fisheye warping, fast dolly movement
```

### 后期处理

- 加速到 1.2x
- 片尾叠加文字：户型/面积/价格（模拟真实看房视频）
- 可做 2-3 个角度拼接成完整看房视频

---

## 口播配音参数

所有样片统一：

```bash
edge-tts --voice zh-CN-XiaoxiaoNeural --rate=-10% --pitch=+0Hz \
  --text "<口播文案>" --write-media <output>.mp3
```

- XiaoxiaoNeural：温暖女声，情感丰富，最适合广告旁白
- rate=-10%：稍慢，让观众听清楚
- BGM 叠加后总音量降到 0.08-0.12

---

## BGM 建议

| 样片 | 风格 | 参考关键词 |
|------|------|-----------|
| s1 香水 | 轻奢、优雅 | luxury ambient, soft piano, minimal elegant |
| s2 火锅 | 温暖、热闹 | warm acoustic guitar, light upbeat, food commercial |
| s3 赛博朋克 | 电子、氛围 | cyberpunk ambient, synthwave, Blade Runner style |
| s4 老照片 | 怀旧、温情 | nostalgic piano, sentimental strings, warm memory |
| s5 房产 | 明亮、舒缓 | modern ambient, positive soft piano, lifestyle |

---

## 生成时间估算

| 样片 | Base Image | I2V | 配音 | 合成 | 合计 |
|------|-----------|-----|------|------|------|
| s1 香水 | ~18s | ~9 min | ~5s | ~10s | ~10 min |
| s2 火锅 | ~18s | ~9 min | ~5s | ~10s | ~10 min |
| s3 赛博朋克 | ~18s | ~28 min | ~5s | ~10s | ~29 min |
| s4 老照片 | ~18s | ~4 min | ~5s | ~10s | ~5 min |
| s5 房产 | ~18s | ~28 min | ~5s | ~10s | ~29 min |
| **总计** | | | | | **~83 min** |

---

## 合成脚本设计（每样片）

```
完整样片结构（15-25 秒）:
│ 首帧静置 1s │ I2V 动画 3-5s │ 末帧 freeze + 文字叠加 2s │
                         ↑ BGM 贯穿全片
                         ↑ 口播旁白覆盖
                         ↑ 底部字幕同步显示
```

ffmpeg 滤镜链（简化）:
```
输入: base_image.png + i2v_video.mp4 + voice.mp3 + bgm.ogg
 → trim + concat + afade + overlay (logo/text) + subtitles
 → 输出: sX_final.mp4 (832x480, 16fps, h264)
```

---

## 参考链接

- 面包房广告成品管线: `~/面包房广告/07_脚本/合成最终视频.py`
- 面包房配音: `~/面包房广告/07_脚本/生成配音.py`
- GPU 服务器: `ssh gpu` (122.226.67.122:40022)
- ComfyUI: `http://localhost:8188`
