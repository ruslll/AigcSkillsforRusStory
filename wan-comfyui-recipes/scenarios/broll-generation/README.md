# 场景 — 空镜素材生成 (B-Roll Generation)

> 新增场景。xianyu s3 赛博朋克街道实战验证。

## 适用需求

"做视频缺空镜/素材不够用"
"赛博朋克、日系街道、森林小屋...什么风格都能做"
"B站/抖音 UP 主，VJ 素材"

## 前置条件

- [ ] Wan 2.1 I2V GGUF Q8_0
- [ ] 场景图：符合目标风格的 base image（SDXL/实拍/AI生成）
- [ ] 832×480, L=81

## 节点编排

与 [电商展示](../ecommerce-display/README.md) 相同标准链。空镜场景通常不需要 IP-Adapter 或 ControlNet。

## 参数标定（xianyu s3 赛博朋克实测）

| 参数 | 推荐 | 说明 |
|------|------|------|
| steps | 20 | 空镜细节多（霓虹灯、水坑、蒸汽），需要足够步数 |
| cfg | 7.0 | 较高 cfg 让 Wan 更严格遵循场景描述 |
| seed | 62 | s3 使用 42+(2*10)=62 |
| L | 81 | 5s 慢推镜 |

## Prompt 工程

### 空镜 Prompt 结构

空镜的关键是**运动方式 + 氛围细节 + 风格锚定**。空镜不需要描述主体（人物/产品），需要描述场景中的多个微动元素。

```
[运镜方式] + [场景主体] + [光线/反射] + [多个微动元素(3-5个)] + [氛围] + [风格锚定]

赛博朋克示例：
"Slow cinematic dolly forward through a wet cyberpunk alley at night, "
"pink and cyan neon lights reflecting in puddles on the ground, "
"light rain drizzle creating ripples on water surface, "
"holographic signs on distant buildings flickering gently, "
"atmospheric mist floating at knee level, steam vents from street grates, "
"smooth steady camera push-in, Blade Runner aesthetic, 4K"
```

### 多元素并发运动

空镜的最大挑战：让 Wan 同时处理 4-6 个微动元素而不互相干扰。

**技巧**：
1. 每个元素用不同的动词：`reflecting`, `creating ripples`, `flickering`, `floating`, `vents`
2. 每个元素加位置限定：`in puddles`, `on distant buildings`, `at knee level`, `from street grates`
3. 运动幅度统一：全用 `gently`, `lightly`, `subtle`, `slow`

### 场景运动词库

| 场景类型 | 运镜 | 微动元素 |
|---------|------|---------|
| 赛博朋克 | `slow dolly forward`, `steady push-in` | 霓虹反射、雨滴涟漪、全息闪烁、蒸汽 |
| 日系街道 | `slow pan right`, `gentle tracking shot` | 樱花飘落、旗帜飘动、树影摇曳、云移动 |
| 森林小屋 | `slow zoom in`, `steady approach` | 树叶沙沙、炊烟袅袅、光影斑驳、蝴蝶飞过 |
| 城市夜景 | `slow tilt up`, `aerial drift` | 车流灯光、窗户灯光、云层移动、星闪烁 |

### 赛博朋克特化负 Prompt

```
"camera shake, handheld jitter, people appearing suddenly, flying cars, "
"daylight, natural sky, green plants, clean dry street, vehicles passing, "
"sudden scene change, fast motion"
```

**核心**：排除 `daylight, natural sky, green plants, clean dry street`——这些是赛博朋克的反面。

## 已验证的经验

### 多元素并发

- s3 成功同时驱动了 6 个运动元素：霓虹反射、雨滴涟漪、全息闪烁、雾气浮动、蒸汽排放、推镜
- 关键是为每个元素提供了空间位置锚（`in puddles`, `on distant buildings`, `at knee level`）
- 如果两个元素空间位置重叠，Wan 会混淆它们

### 风格锚定词的效果

- `Blade Runner aesthetic` → 显著影响色调（青+粉紫+暗色）
- 只用颜色描述不够——Wan 对文化标签（`Blade Runner`, `Harry Potter`）有很强的风格关联
