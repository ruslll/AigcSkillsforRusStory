# 场景 — 老照片复活 (Photo Animation)

> 新增场景。xianyu s4 复古照片动画实战验证。

## 适用需求

"让老照片动起来"
"AI 让静态照片变成动态肖像"
"哈利波特魔法照片效果"
"送给爸妈/情侣/家人的定制礼物"

## 前置条件

- [ ] Wan 2.1 I2V GGUF Q8_0
- [ ] 人像照片：最好是正脸或 45° 角，五官清晰
- [ ] 明确 ethnicity（种族）—— Wan 默认偏西方面孔
- [ ] 832×480, L=81

## 节点编排

标准 I2V 节点链。未使用 IP-Adapter FaceID（s4 测试时不可用），结果面部一致性仍可接受——因为 base image 本身是一张完整的人像且动作幅度极小。

如果需要 IP-Adapter，插入位置：
```
LoadImage (参考人脸) → IPAdapterUnifiedLoader (FaceID) → WanI2V
```

## 参数标定（xianyu s4 复古照实测）

| 参数 | 推荐 | 说明 |
|------|------|------|
| steps | **12** | 人像微动不需要高步数；12 步足够 |
| cfg | **5.5** | 较低 cfg 让人像更自然，高 cfg 可能僵化 |
| seed | 72 | 42+(3*10)=72 |
| L | 81 | 5s |

**为什么 steps=12 足够？**
- 人像动画的运动幅度极小（眨眼、发丝微动、光线变化）
- 高步数（15-20）不会带来可见的画质提升
- 省 40% 时间（17min vs 29min）

## Prompt 工程

### 人像 Prompt 核心原则：微动，不是大动

```
原则：让观众觉得"照片活了"，但说不出具体哪里在动。

正确：subtle natural eye blink, a few strands of hair moving gently
错误：head turning, body swaying, hand gestures, mouth opening
```

### 正 Prompt 结构

```
[人物描述] + [微动细节(3-4个)] + [光影氛围] + [风格锚定]

示例（s4 复古东方女性）：
"Gentle portrait animation of an East Asian woman smiling softly, "
"subtle natural eye blink, a few strands of black hair moving gently "
"in a barely perceptible breeze, warm afternoon sunlight shifting "
"very subtly across her face, background curtains swaying slightly, "
"natural micro-movements only, photorealistic, nostalgic warm atmosphere, "
"Harry Potter living portrait aesthetic, single continuous shot, "
"not dramatic just barely alive, 4K"
```

### 微动元素词库

| 效果 | 关键词 |
|------|--------|
| 眨眼 | `subtle natural eye blink`, `slow gentle blink`, `barely perceptible eye movement` |
| 发丝 | `a few strands of hair moving gently`, `hair stirring in barely perceptible breeze` |
| 微笑 | `smiling softly`, `corners of mouth lifting slightly` |
| 光线 | `sunlight shifting very subtly across face`, `warm light gently changing` |
| 背景 | `curtains swaying slightly`, `shadows shifting gently` |
| 眼神 | `eyes glistening subtly`, `gentle eye movement`, `looking softly` |

### 负 Prompt — 关键排除

```
# 通用质量

# 人像特化（最关键的部分！）
"fast movement, head turning, body swaying, walking, hand gestures, "
"mouth opening to speak, exaggerated facial expression, face morphing, "
"identity change, unnatural face distortion, background completely changing, "
"camera zoom in or out, Western face transformation"
```

### 种族/Ethnicity 指定

**这是人像场景最容易忽略但最重要的环节。**

| 目标 | 正 prompt | 负 prompt |
|------|----------|----------|
| 东方/中国人 | `East Asian Chinese woman/man`, `black hair`, `East Asian facial features` | `Western face transformation, Caucasian features, blonde hair, European facial structure` |
| 日系 | `Japanese woman/man`, `black/dark brown hair`, `East Asian features` | 同上 |
| 韩系 | `Korean woman/man`, `East Asian features` | 同上 |
| 西方 | `Caucasian woman/man`, `European features` | `Asian features, East Asian face` |

## 已验证的经验

### v1 → v2：从西方面孔到东方面孔

- **v1 翻车**：Wan 生成的女性面孔偏西方面孔特征（高鼻梁、深眼窝）
- **根因**：Wan 训练数据以西方人像为主，默认偏向西方特征分布
- **修复三连**：
  1. Base image (SDXL) 重做：prompt 明确 `East Asian Chinese woman, 1990s Chinese family photo style, black hair`
  2. I2V 正 prompt 加 `East Asian woman, black hair`
  3. I2V 负 prompt 加 `Western face transformation, Caucasian features, blonde hair`

### 动作幅度的 sweet spot

- s4 的 "natural micro-movements only" + "not dramatic just barely alive" 是关键
- 如果不加这些限定，Wan 会把静态人像变成明显动作（转头/张嘴）
- 老照片复活的魅力在 "barely perceptible"——几乎察觉不到的微动

### cfg 的选择

- cfg=5.5 对人像优于 cfg=7.0
- 低 cfg 让人像更柔和自然，高 cfg 可能让面部变得过于"锐化"
- 如果面部出现不自然的纹理或僵硬感——降 cfg
