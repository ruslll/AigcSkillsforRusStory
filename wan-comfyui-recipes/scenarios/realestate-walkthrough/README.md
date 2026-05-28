# 场景 — 房产室内漫游 (Real Estate Walkthrough)

> 新增场景。xianyu s5 现代客厅漫游实战验证。

## 适用需求

"一张效果图生成室内漫游视频"
"VR 看房 / 民宿展示 / 装修案例展示"
"毛坯房/未完工都能做——AI 填充空间"

## 前置条件

- [ ] Wan 2.1 I2V GGUF Q8_0
- [ ] 室内效果图：最好是广角透视，显示空间深度
- [ ] 832×480, L=81

## 节点编排

标准 I2V 节点链，同 [电商展示](../ecommerce-display/README.md)。

## 参数标定（xianyu s5 现代客厅实测）

| 参数 | 推荐 | 说明 |
|------|------|------|
| steps | 20 | 室内细节多（窗户、窗帘、植物、光影），需高步数 |
| cfg | 7.0 | 较高 cfg 保持空间结构稳定 |
| seed | 82 | 42+(4*10)=82 |
| L | 81 | 5s 慢推镜 |

## Prompt 工程

### 室内 Prompt 结构

```
[运镜方式] + [空间主体] + [光线(最重要的元素!)] + [微动元素(3-4个)] + [氛围] + [风格锚定]

示例（s5 现代客厅）：
"Smooth cinematic dolly-in through a bright modern living room, "
"warm sunlight streaming through large windows creating light beams, "
"sheer white curtains gently swaying in a subtle breeze, "
"monstera plant leaves subtly moving, camera slowly pushing forward "
"toward the window view, dust motes floating in sunbeams, "
"warm and airy residential atmosphere, real estate walkthrough cinematography, "
"single continuous smooth shot, 4K"
```

### 室内微动元素库

| 元素 | 关键词 |
|------|--------|
| 窗帘 | `sheer white curtains gently swaying`, `curtains billowing subtly`, `drapes moving in gentle breeze` |
| 植物 | `monstera leaves subtly moving`, `plant leaves rustling gently`, `indoor plants swaying` |
| 光线 | `sunlight streaming through windows`, `light beams shifting`, `sunbeams with dust motes` |
| 灰尘粒子 | `dust motes floating in sunbeams`, `tiny particles dancing in light` |
| 窗外 | `clouds drifting past window`, `trees swaying outside`, `distant city view` |

### 室内特化负 Prompt

```
"camera shake, handheld bouncing, furniture moving or changing position, "
"walls warping or bending, people or pets appearing, dark shadows expanding, "
"cold blue lighting replacing warm tones, ceiling coming into view, "
"distorted perspective, fisheye warping, fast dolly movement"
```

**核心**：
- `walls warping or bending` — 室内透视最容易翻车的地方
- `cold blue lighting replacing warm tones` — 房产需要温暖感
- `distorted perspective, fisheye warping` — 广角畸变是灾难

## 已验证的经验

### 空间透视稳定性

- s5 成功保持了客厅的透视结构，墙面无弯曲、家具无变形
- 原因：steps=20 + cfg=7.0 提供了足够的空间约束
- 如果 steps 太低（<15），室内透视容易在推镜过程中漂移

### 光线的双重角色

- 光线在室内场景中不是"附加效果"而是"空间定义者"
- `warm sunlight streaming through large windows creating light beams` → 同时描述了光源、空间大小（large windows）、氛围（warm）
- 光线是连接"空间"和"氛围"的桥梁

### 运动速度

- `slowly pushing forward` 比 `dolly-in` 更可控
- 如果推镜速度太快，Wan 可能会拉伸空间或产生透视畸变
- 加 `single continuous smooth shot` 强调连续性
