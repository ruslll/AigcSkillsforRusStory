# 场景 — 餐饮美食视频 (Food Video)

> 新增场景，不在原始 10 场景列表中。xianyu s2 火锅实战验证。

## 适用需求

"拍个火锅/奶茶/菜品视频"
"让食物看起来更有食欲"
"美团/大众点评/小红书菜品展示"

## 前置条件

- [ ] Wan 2.1 I2V GGUF Q8_0
- [ ] 食物图：俯拍最佳，光线温暖，食物居中
- [ ] 832×480, L=81

## 节点编排

与 [电商展示](../ecommerce-display/README.md) 相同标准链，差异仅在 prompt。

## 参数标定（xianyu s2 火锅实测）

| 参数 | 低保底 | 推荐 | 高画质 | 说明 |
|------|--------|------|--------|------|
| steps | 12 | 15 | 20 | 火锅沸腾需要足够步数 |
| cfg | 5.5 | 6.0 | 6.5 | 不宜过高——食物颜色会失真 |
| seed | 42 | — | — | 同一 seed 可复现 |

## Prompt 工程

### 食物 Prompt 4 要素

```
[视角] + [核心动作] + [蒸汽/光泽/颜色变化] + [光影氛围]

示例（火锅）：
"Top-down view of a boiling hotpot, red chili oil broth bubbling vigorously "
"in the center, thin elegant wisps of steam rising vertically, "
"fresh meat slices slowly warming and changing color in the broth, "
"chili peppers gently drifting on the surface, glossy oil shimmering "
"with appetizing highlights, slow motion food cinematography, "
"warm golden lighting, single continuous shot, 4K"
```

### 食物动作词库

| 效果 | 关键词 |
|------|--------|
| 沸腾 | `bubbling vigorously`, `simmering`, `rolling boil`, `gentle simmer` |
| 蒸汽 | `thin elegant wisps of steam`, `steam rising vertically`, `aromatic steam` |
| 油脂 | `glossy oil shimmering`, `appetizing highlights`, `golden oil slick` |
| 变色 | `slowly warming and changing color`, `browning`, `caramelizing` |
| 芝士 | `cheese slowly melting`, `stretching mozzarella`, `gooey texture` |

### 火锅场景特化负 Prompt

```
# 通用质量
"low quality, blurry, distorted, ugly, watermark, text..."

# 食物场景特化（关键！）
"fog, haze, heavy smoke, mist filling the frame, whole room visible, "
"dark lighting, cold blue tones, raw frozen meat, completely empty pot, "
"steam covering the entire image, overcooked food"
```

**要点**：蒸汽需要是 "thin elegant wisps"——如果负 prompt 不够，Wan 会把蒸汽变成浓烟/大雾，遮挡整个画面。

## 已验证的经验

### 蒸汽 vs 浓烟

- **v1 翻车**：蒸汽变成浓雾，画面全白
- **根因**：Wan 对 "steam" 的理解倾向于大量扩散的蒸汽
- **修复**：正 prompt 加 `thin elegant wisps of steam rising vertically`，负 prompt 加 `fog, haze, heavy smoke, mist filling the frame, steam covering the entire image`
- 黄金比例：正 prompt 描述蒸汽的形态（thin/wisps/vertically），负 prompt 排除过量（fog/haze/filling frame）

### 颜色温度

- 食物视频必须用暖色灯光描述：`warm golden lighting`
- 负 prompt 必须排除冷色：`cold blue tones`
- 冷色调让食物看起来不新鲜/生的

### 动作幅度

- 沸腾场景天然需要大动作（bubbling）——但不要让整个锅都沸腾
- `bubbling vigorously in the center` → 中心沸腾，边缘平静 → 自然
