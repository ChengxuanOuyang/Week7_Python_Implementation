# Week 8 · AFM 调平如何改变形貌？

**Case 3 · Python implementation · 2026-12-03**

这周只做一个新的对照实验。用同一张合成 AFM 图，把人为倾斜打开和关掉，再问平面调平究竟扣了什么。关掉倾斜后，全图一阶拟合仍扣出 **9.29 nm** 峰谷差的斜坡。改用已知基底像素拟合，降到 **1.82 nm**，校正后的形貌也更接近干净目标。

## 1. 教授的反馈与本周回应

| 上次会议 | 教授希望我能解释 | 本周如何回应 |
| --- | --- | --- |
| 4:36–7:36 | Oracle mask 和 learned mask 分别从哪张图、按什么规则选像素？ | 图 1 展示选点与扣除的范围。第 3 节给出 O1 和 ML1 的实际阈值及掩膜来源。 |
| 7:47–9:22 | Learned mask 的「学习」具体发生在哪里？ | ML1 下分别解释作者如何训练 U-Net、我们怎样用固定权重做推理，以及谁负责拟合平面。 |
| 9:22–10:38 | 能否画出每种方法，先讲预期，再解释实际结果？代码注释能否更具体？ | 每种方法按流程、预期、实测、适用条件排列。Python 注释说明固定了哪些变量、为什么做高度零点对齐，以及如何验证结果。 |
| 10:38–11:31 | 各种扣除方法的区别，怎样解释成图中的形貌变化？ | 图 2 把扣除面、校正剖面和有符号残差放在同一条横坐标上，可沿同一个位置追踪误差。 |

时间来自上次会议 transcript 截图。表中的本周回应是这份报告的整理方案。

## 2. 实验设计与掩膜示意

**原始输入 = 干净目标（物体 + 真实基底起伏）+ 固定噪声 + 人为加上的已知倾斜。** Tilt ON 用原始观测图，Tilt OFF 用相同干净目标加同一份噪声。O1 两次使用同一掩膜。这样可以检查估计的平面里，有多少空间趋势在倾斜为零时依然存在。

本周重跑 **M0、M1、O1**，其余方法引用 Week 7 的实测，用来解释为什么要控制拟合像素和模型阶数。下面的「预期」按方法原理表述，以便与实测逐项核对。

![图 1。Case 3 实际已知掩膜与校正范围](case3_mask_schematic.png)

**图 1。** 左边是原始观测图。中间是 O1 实际用的掩膜，白色参与第二次拟合，黑色物体像素跳过。右边示意扣除范围。拟合完以后，平面在白区和黑区都会被扣除，因此保留了可供测量的整张物体高度图。Week 7 的阶段图还显示了各步实际扣掉的面。 [Week 7 阶段证据图](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/figures/04_stage_evidence.png)

## 3. 每个方法怎么做、预期什么、实际怎样

![九种已评估方法的操作示意](case3_method_schematic.png)

**方法示意。** 浅绿色标出本周重跑的三组。普通一阶段方法的选点用于第一次操作，O1、ML1 和 M6a 的掩膜用于初始平面后的校正。

下文 RMSE 均指与干净目标对齐常数高度零点后的全图误差，单位为 nm。「基底起伏系数」来自基底像素上对已知起伏成分的回归，约 100% 表示该成分幅度接近真值。它衡量的是这一项真实起伏，物体形状还要看剖面。 [Week 7 原始指标表](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/metrics_vs_clean.csv)

### M0 · 全图均值归零

- **流程**　输入 → 用全图计算一个均值 → 每个像素减同一个数。
- **预期与实测**　只移动高度零点。Tilt OFF 的全图 RMSE 为 **0.500**，主要反映加入的噪声。Tilt ON 为 **1.386**，包含未去除的倾斜。两次扣除场的峰谷差都是 **0.00**，因为扣的是常数。
- **适用与局限**　适合做高度零点基线，保留像素间的高度差。整体倾斜和弯曲也会保留。

### M1 · 全图一阶平面调平

- **流程**　输入 → 用每个像素拟合平面 a + bx + cy → 全图减平面。
- **预期与实测**　它能扣掉加上去的平面，同时也会吸收全图高度里原有的一阶趋势。Tilt OFF 仍扣掉 **9.29 nm** 峰谷差，Tilt ON 扣掉 **14.56 nm**。两次 RMSE 都是 **2.631**。
- **适用与局限**　适合背景近似平面，且基底像素在图中分布充分的情况。实现简单，容易核对。较大的物体或分布偏在一边的物体会影响估计的斜率。

### O1 · 已知掩膜一阶平面调平

- **流程**　输入 → 先扣 M1 的全图平面 → 用已知基底像素拟合剩余一阶平面 → 从全图扣掉第二个平面。掩膜来自已知物体通道，高度 **> 0.500 nm** 的像素排除。存档的掩膜与这个规则逐像素一致，约 **83.6%** 像素参加第二次拟合。固定掩膜时，两次扣除的总效果等同于直接用这些像素拟合原图。
- **预期与实测**　排除凸起后，物体对估计斜率的影响应变小。Tilt OFF 的扣除面峰谷差降到 **1.82 nm**，Tilt ON 为 **7.81 nm**。两次 RMSE 都是 **0.660**，但基底本身的真实起伏和噪声仍会影响拟合。
- **适用与局限**　适合作为有已知物体位置的合成对照，也对应实测中能独立识别裸露基底时的做法。普通 AFM 图通常需要人工或模型先估计掩膜。

### ML1 · 预测掩膜一阶平面调平

- **流程**　原始观测图 C03–06 → afMLevel 内部预处理 → 预训练 MLMask 对像素打分 → 以 **0.5 概率阈值**生成二值掩膜 → 恢复原图尺寸并清理小区域。Week 7 约 **84.9%** 的像素进入拟合。校正仍是先扣 M1，再用所选像素拟合剩余一阶平面，从全图扣掉。模型内部用于推理的预处理单独作用于网络输入。
- **机器怎么学的**　作者用真实 AFM 高度图训练 U-Net，并从人工调平后的图生成参考掩膜。训练时用像素预测和参考掩膜之间的误差更新模型权重。我们加载发布的权重给原始观测图选点，权重保持固定。干净目标用于评估输出。 [afMLevel 模型卡](https://huggingface.co/Heath-AFM-Lab/afMLevel-mask-unet)
- **预期与实测**　预测掩膜选到充分裸露的基底时，结果应接近 O1。Week 7 的 RMSE 为 **0.686**，O1 为 **0.660**，基底起伏系数分别约为 **99.6%** 和 **99.7%**。这一实测来自原始带倾斜图。
- **适用与局限**　适合物体位置未知、图像又接近模型训练条件的场景。能减少手动选点。漏标凸起或误排基底都会改变拟合。O1 的 **0.500 nm** 是高度阈值，ML1 的 **0.5** 是模型概率阈值。

### M2 · 全图二阶多项式背景扣除

- **流程**　输入 → 用全图拟合总次数为 2 的多项式 → 全图减拟合面。相较一阶，模型多了 x²、xy、y² 三项。
- **预期与实测**　多出的项能描述弯曲畸变。Case 3 注入的是平面，额外自由度也可能吸收真实结构。Week 7 RMSE **3.869**，高于全图一阶的 **2.631**。
- **适用与局限**　有证据表明存在扫描器的宽尺度弯曲时有用。物体或真实起伏参与拟合时，误扣风险增加。

### M4 · 已知掩膜二阶多项式背景扣除

- **流程**　输入 → 用和 O1 相同的已知基底像素直接拟合二阶面 → 从全图扣掉，对照 O1 时主要改变拟合阶数。
- **预期与实测**　掩膜可以减弱物体对拟合的影响，二阶面仍可能吸收基底起伏。Week 7 RMSE **0.919**，基底起伏系数约 **82.0%**。相同掩膜下的 O1 分别为 **0.660** 和 **99.7%**。
- **适用与局限**　适合有可靠基底选点，同时有独立证据支持背景弯曲的场景。真实基底的慢变化和曲面背景重叠时，需要用剖面或独立参照判断。

### M5 · Gwyddion 自动基底展平（Flatten Base）

- **流程**　按手册，Gwyddion 结合自动掩膜、局部平面方向估计和多项式调平，让代表平坦基底的高度分布峰变尖。本项目使用归档的最终图和总扣除面。
- **预期与实测**　真实平坦基底经过合理校正后，高度应更集中。Case 3 的基底本身有起伏，Week 7 的基底起伏系数只剩 **13.3%**，RMSE **1.621**。手册里的紫色尖峰表示许多像素高度接近，峰形本身无法给出这些像素的位置或证明样品原本有多平。
- **适用与局限**　适合预期基底平坦且表面有凸起的图。适用性取决于这个物理假设。Case 3 的归档只支持检查总效果，无法逐步核对内部掩膜和扣除面。 [Gwyddion 官方手册](https://gwyddion.net/documentation/user-guide-en/leveling-and-background.html)

### M6a · afMLevel 完整学习掩膜流程（MLMask）

- **流程**　输入 → 包内初始全图平面调平 → 对初步调平图预测掩膜 → 按掩膜做逐行中位数校正 → 按掩膜再拟合并扣除平面。ML1 的掩膜以原始观测图送入模型接口。两组入口不同，本例存档里的最终拟合掩膜逐像素相同。
- **预期与实测**　逐行校正可以处理扫描行偏移，也可能吸收真实起伏。Case 3 不含人为加入的行跳变。Week 7 的阶段图能看到逐行扣除形成的水平条带。RMSE 为 **0.989**，高于 ML1 的 **0.686**。相同的掩膜让我们可以把这次差异追踪到整体校正流程，阶段图进一步显示了逐行扣除的空间分布。
- **适用与局限**　适合有行偏移证据、且每条扫描线仍有足够基底像素的图。可同时处理行偏移和整体斜率，真实沿行形貌也可能部分进入估计。

### M6b · afMLevel 完整背景预测流程（MLBackground）

- **流程**　输入 → 包内初始全图平面调平 → 由背景 U-Net 预测背景高度图 → 对预测背景做三阶逐行拟合 → 扣掉处理后的背景图。该流程不需要先生成物体掩膜。
- **预期与实测**　背景模型能处理比单个平面更复杂的空间趋势。Week 7 的 RMSE 为 **1.138**，基底起伏系数 **58.6%**。剩余倾斜系数绝对值约 **6.6%**，较小的剩余倾斜与真实起伏损失同时出现。
- **适用与局限**　适合有复杂背景、且能用参考样品或其他观测验证预测的场景。预测背景可能混入真实基底结构。扣除图和同位置剖面可帮助判断具体扣去了什么。 [afMLevel 源码](https://github.com/mayatek1/afMLevel)

上周档案里的 **M3** 是逐行对齐方法。Case 3 无人为行跳变，因此没有 M3 的独立实测。M6a 包含逐行阶段，其阶段扣除图可用于理解逐行操作的影响。

## 4. 结果怎么读，能得出什么结论？

| Week 8 实测方法 | 扣除面全图峰谷差 OFF / ON（nm） | 对干净目标的 RMSE OFF / ON（nm） |
| --- | ---: | ---: |
| M0 · 全图均值归零 | 0.00 / 0.00 | 0.500 / 1.386 |
| M1 · 全图一阶平面 | 9.29 / 14.56 | 2.631 / 2.631 |
| O1 · 已知掩膜一阶平面 | 1.82 / 7.81 | 0.660 / 0.660 |

![图 2。零倾斜时的扣除面、校正高度和有符号误差](case3_tilt_control.png)

| 图 2 | 看哪里 | 能得出什么 |
| --- | --- | --- |
| **A · 扣掉了什么** | 在 y = 2.500 µm 处看橙线。黑色零线同时对应已知倾斜和居中后的 M0 扣除。 | 橙线从左到右上升，说明全图拟合右边减得多、左边减得少。青线更接近零，说明排除前景后，额外扣掉的斜坡变小。 |
| **B · 保留了什么** | 看两座峰和峰两侧的基底，三条线都在同一个位置。 | 物体仍然可见，但橙线的右边峰顶和右侧基底都低于干净目标。 |
| **C · 哪里变形了** | 高于零表示校正图偏高，低于零表示偏低。 | 橙线从左侧的正误差转到右侧的负误差，能直接看到 A 的扣除如何反映到形貌上。青线在这条剖面上更贴近零。 |

**本次图像改进**　增加了有符号残差剖面，三个面板共用同一条横坐标。所有高度以 nm 显示。表格中 **9.29 nm 和 1.82 nm** 是整个二维扣除面的峰谷差，图 2 展示的则是其中一条剖面。

**为什么同一方法开关倾斜后，误差几乎一样？** 对固定像素做一阶最小二乘拟合时，输入加上一个同阶平面，拟合结果就多出这个平面。减回去时，新增平面被精确抵消。每种方法从「干净目标 + 噪声」中估计出的那部分斜坡仍会被扣掉。程序逐像素检查了这一点，M1 和 O1 开关后的最大对齐差异均小于 10⁻¹² nm。 [Week 8 结果表](metrics.csv)

## 5. Week 7 控制变量比较与两周结论

以下 Week 7 比较使用同一张带倾斜的输入 C03–06、同一个干净目标和相同的高度对齐规则。RMSE 越小，表示整张图越接近干净目标。基底起伏系数越接近 100%，表示已知基底起伏的幅度保留得越好。

| 对比组 | 固定了什么、改变了什么 | 实测与解释 |
| --- | --- | --- |
| **M1 全图一阶 → O1 已知掩膜一阶 → ML1 预测掩膜一阶** | 固定一阶平面和最小二乘，只改变选点规则。M1 对 O1 检查排除前景的作用，O1 对 ML1 检查预测掩膜能否接近已知掩膜。 | RMSE 依次为 **2.631、0.660、0.686 nm**。基底起伏系数为 **95.3%、99.7%、99.6%**。本例中，排除物体明显减小误差，预测掩膜的结果接近已知掩膜。 |
| **M1 全图一阶 → M2 全图二阶** | 固定全图像素，只提高多项式阶数。 | RMSE 从 **2.631** 升至 **3.869 nm**。在有前景且人为干扰是平面的输入上，二阶曲面增加了变形。 |
| **O1 已知掩膜一阶 → M4 已知掩膜二阶** | 固定同一张已知掩膜，只改变背景模型阶数。 | RMSE 从 **0.660** 升至 **0.919 nm**，基底起伏系数从 **99.7%** 降到 **82.0%**。即使选点相同，二阶曲面也多扣掉了一部分真实起伏。 |
| **ML1 预测掩膜一阶 → M6a 完整 MLMask** | 本例归档确认两组初始平面在数值精度内一致，最终拟合掩膜逐像素相同。M6a 在最终平面前增加掩膜逐行中位数校正。 | RMSE 从 **0.686** 升至 **0.989 nm**，基底起伏系数从 **99.6%** 降至 **97.1%**。阶段扣除图中的水平条带显示了逐行步骤具体改动的空间位置。 |
| **M6a 完整 MLMask ↔ M6b 完整 MLBackground** | 输入和评估相同。学习目标和后续扣除步骤一起变化，因此这组比较评估整条流程。 | RMSE 为 **0.989 / 1.138 nm**，基底起伏系数为 **97.1% / 58.6%**，剩余倾斜系数绝对值约 **34.6% / 6.6%**。M6b 在本例留下的倾斜更少，同时压低了更多真实起伏。 |

[Week 7 指标表](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/metrics_vs_clean.csv) · [逐步扣除图](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/figures/04_stage_evidence.png)

### ML1、M6a、M6b 的区别

| 方法 | 先扣什么 | 模型输出及用途 | 接下来扣什么 |
| --- | --- | --- | --- |
| **ML1 · 预测掩膜一阶平面** | M1 的全图一阶平面 | 把原始观测图交给 MLMask 接口，预测的是**哪些像素可以参与拟合**。包内部另有推理预处理。 | 用选出像素拟合剩余的一阶平面，从整张图扣掉。 |
| **M6a · 完整 MLMask** | afMLevel 的初始全图平面 | 用初步调平图调用同一个预训练掩膜模型。结果也用于**选择拟合像素**。 | 先按掩膜扣逐行中位数，再用掩膜拟合并扣最终平面。 |
| **M6b · 完整 MLBackground** | afMLevel 的初始全图平面 | 另一套预训练模型直接预测**各位置应扣多少高度**，流程无需前景掩膜。 | 对模型预测的背景高度做三阶逐行拟合，再从初步调平图扣掉这一背景。 |

**从这些对照能得出什么？**

- **看背景校正，也要看物体和基底有没有变形。** M0 在带倾斜输入上的 RMSE 为 **1.386 nm**，虽然它保留了空间倾斜，仍比全图一阶的 **2.631 nm** 小。Gwyddion M5 的剩余倾斜绝对值仅约 **4.8%**，但基底起伏系数约为 **13.3%**。这些结果说明单看图有多平、剩余倾斜有多少，都不足以判断形貌保真度。
- **全图分数和单个物体的位置可以给出不同评价。** Week 7 固定剖面的左峰测点，M6a 的有符号误差约 **−0.02 nm**，ML1 约 **+0.61 nm**。在右峰测点则是 **−0.62 nm** 和 **+0.05 nm**，而 ML1 的全图 RMSE 较低。汇报时应同时看两个峰、周围基底和全图误差。 [固定剖面测点误差表](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/profile_truth_peak_errors.csv)
- **区分软件复现和形貌验证。** 上周 M0、M1、M2、M4 在 Python 和 Gwyddion 中对齐高度零点后达到数值精度的一致，这验证了对应操作。与干净目标的比较才检验校正后的形貌。 [Python 与 Gwyddion 对照表](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/python_vs_gwyddion.csv)
- **Week 8 补上了原因证据。** 倾斜关掉后，全图一阶仍扣出 **9.29 nm** 峰谷差，而 O1 为 **1.82 nm**。对于这张输入，应先用一阶模型比较选点，再根据独立证据决定是否需要弯曲或逐行校正。这个结论来自一张合成图。开关倾斜时 ML1 是否仍选中相同像素，需要单独验证。

## 6. Python 代码怎么读

| 代码位置 | 对应报告中的哪一步 |
| --- | --- |
| Week 7 的 `load_archive()` | 读取校准后的 nm 高度、真实起伏、噪声和已知倾斜，同时核对合成关系与 O1 掩膜。 |
| Week 7 的 `fit_surface(height, keep, degree)` | `keep` 决定哪些像素进入最小二乘。得到的平面或曲面会在每个像素位置求值。 |
| Week 8 的 `run()` | 创建 Tilt ON 和 Tilt OFF，记录第一次扣除与 O1 的第二次扣除。对照 clean target 时只去掉高度零点差，然后算 RMSE 和峰谷差。 |
| Week 8 的 `write_figure()` 和 `write_mask_figure()` | 用中间两条像素行插值得到 y = 2.500 µm 的共同剖面，并用实际 O1 掩膜画出选点示意。 |
| Week 8 的 `write_method_schematic()` | 将两周的流程画在同一张示意图中。 |

使用 Week 7 的 Python 环境，从 Week 8 目录运行。重跑需要现有的合成 Gwyddion 档案，以及 NumPy、Matplotlib 和 gwyfile。

```sh
python run_tilt_control.py "/path/to/case03-1_saved_2026-10-27.gwy"
```

[Week 8 Python 脚本](run_tilt_control.py) · [Week 7 Python 实现](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/code/week7_case03.py)

## 7. Meeting English

> I switched off the known tilt in Case 3 while keeping the objects, substrate corrugation and noise fixed. I expected the all-pixel fit to remove some slope even with the tilt off, because it also sees the objects. It removed a plane with a peak-to-peak range of 9.29 nm. Using the known substrate mask reduced that range to 1.82 nm. The signed residual shows where the all-pixel fit raises the left side and lowers the right side relative to the clean target.
>
> The mask selects which pixels estimate the plane. I subtract the fitted plane everywhere, including over the objects. O1 uses known synthetic object heights and a 0.500 nm cutoff. In Week 7, ML1 used a pretrained U-Net and a probability cutoff of 0.5. The model selected the pixels and least squares estimated the plane. For Week 8, I used a fixed oracle mask in the tilt control.
>
> The Week 7 controls help explain why. At fixed first-order fitting, changing the fit pixels reduced the error. With the same oracle mask, switching to a quadratic fit removed more genuine corrugation. ML1 and M6a used the same fit pixels on this input, and M6a added row correction. M6b instead predicted a background height field and left less tilt, with a larger loss of corrugation.
