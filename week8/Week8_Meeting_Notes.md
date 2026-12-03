# Week 8 · Case 3 零倾斜对照

**研究问题**　如果 AFM 输入中没有人为加入的倾斜，平面调平还会扣掉什么？这能帮助解释上周的全图拟合为什么偏离干净目标。

## 实验设计

上周的合成输入由干净目标、已知倾斜和固定噪声组成。干净目标包含物体与真实基底起伏。本周保留原始输入作 **Tilt ON**，用同一份干净目标和同一份噪声构造 **Tilt OFF**。运行上周的三个方法，前后只切换已知的加性倾斜。

| 方法 | 先扣什么 | 谁参与拟合，后面再扣什么 |
| --- | --- | --- |
| M0 · 全图均值归零 | 全图均值 | 全图用来计算同一个常数，到此结束。 |
| M1 · 全图一阶平面调平 | 全图拟合的一阶平面 | 所有像素都用于拟合，物体和基底都影响结果，到此结束。 |
| O1 · 已知掩膜一阶平面调平 | 与 M1 相同的首个平面 | 合成数据提供已知基底像素。在初步校正图上用这些像素拟合第二个一阶平面，再从全图扣掉。固定掩膜时，两次扣除的总效果等于直接用已知基底像素拟合原图。 |

**跑前预期**　M0 只改零点。关掉人为倾斜后，如果 M1 仍扣出斜坡，就说明输入中其余成分也能影响平面。排除物体后，预期 O1 扣掉的额外空间趋势会变小。

## 掩膜怎么做？ML1 在哪里用到机器学习？

**掩膜（mask）是一张和高度图对齐的选点图。** 按本项目的拟合掩膜配色，白色表示该像素参与拟合，黑色表示该像素跳过拟合。拟合得到的平面从整张图扣除，物体所在位置也一起校正，仍可用于后续的形貌和剖面比较。

| 方法 | 掩膜来源 | 两种 0.5 的含义 |
| --- | --- | --- |
| O1 · 已知掩膜一阶平面调平 | 读取合成 Case 3 存档里的掩膜。代码核对了它和物体真值通道的高度阈值逐像素一致。 | **0.500 nm 是物体高度阈值。** 物体真值通道中，高于该值的像素排除，其余纳入拟合。 |
| ML1 · 预测掩膜一阶平面调平 | 把原始观测图 C03–06 交给 afMLevel 的预训练 MLMask。包内部先做用于推理的调平、缩放和归一化，U-Net 再预测每个像素属于前景的分数。 | **0.5 是模型输出的概率阈值，无单位。** 程序以此生成二值掩膜，再恢复到原图尺寸并清理小区域。最终返回值 1 的像素参与拟合。 |

**作者怎么训练模型？** afMLevel 作者用真实 AFM 高度图训练 U-Net，并从人工调平后的图像通过自动阈值生成参考掩膜。训练时，网络的像素预测与参考掩膜比较，误差用来更新权重。我们在 Week 7 加载作者发布的权重，用固定权重给 Case 3 生成掩膜。这一步叫**推理（inference）**。ML1 的模型只接收观测图，干净目标用于最后评估校正结果。 [afMLevel 模型卡](https://huggingface.co/Heath-AFM-Lab/afMLevel-mask-unet)

**先扣什么，再扣什么？** O1 和 ML1 的校正都先扣掉同一个全图一阶平面，再在第一步的残差上，用各自选出的像素做一阶最小二乘拟合，最后把第二个平面从整张残差图扣掉。ML1 的掩膜由原始观测图经过模型内部预处理生成，预处理的作用是为网络准备输入。**模型负责选点，最小二乘负责算平面。** [Week 7 Python 实现](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/code/week7_case03.py)

**和本周实验的关系。** ML1 是上周的方法。本周的倾斜开关实验运行了 M0、M1 和 O1，其中 O1 在两次输入上使用同一个已知掩膜。下面的开关结果针对这三组。ML1 的掩膜取决于输入，是否随开关倾斜而变化需要单独检查。

## 结果

![Case 3 零倾斜对照图](case3_tilt_control.png)

**图 A**　在 Tilt OFF 时，已知倾斜是黑色零线。橙色和青色是算法实际扣掉的总平面在同一位置的剖面，绘图时去掉了平面的常数偏移。橙线越往右越高，意味着 M1 越往右减得越多。

**图 B**　同一位置的干净目标和校正结果。以对齐后的全图高度零点来比较，M1 在剖面左侧把基底抬高、在右侧把基底压低，右侧物体峰附近也低于干净目标。O1 的曲线更接近干净目标，但仍能看到残留误差。剖面取在 \(y=2.500\,\mu\mathrm{m}\)，用两条相邻像素行插值得到。

| 方法 | Tilt OFF 扣除面全图峰谷差（nm） | Tilt ON 扣除面全图峰谷差（nm） | Tilt OFF 对干净目标的 RMSE（nm） | Tilt ON 对干净目标的 RMSE（nm） |
| --- | ---: | ---: | ---: | ---: |
| M0 · 全图均值归零 | 0.00 | 0.00 | 0.500 | 1.386 |
| M1 · 全图一阶平面 | 9.29 | 14.56 | 2.631 | 2.631 |
| O1 · 已知掩膜一阶平面 | 1.82 | 7.81 | 0.660 | 0.660 |

峰谷差是整张扣除图的最大值减最小值。RMSE 是整张校正图与干净目标先对齐常数高度零点后的均方根误差。M0 虽然减了一个常数，峰谷差仍为零。图 A 展示的是一条剖面，表里用的是全图。

## 为什么开、关倾斜时，M1 和 O1 的误差各自一样？

用同一批像素做一阶最小二乘拟合时，**给输入加一个平面，拟合结果就会多出这个平面**。因此，两种方法都把加入的已知平面扣掉了，同时也扣除了它们从「干净目标 + 噪声」里拟合出来的那部分平面。程序逐像素检查了这一点，开、关倾斜时两张对齐后的输出最大差异都小于 \(10^{-12}\) nm。

在这张 Case 3 图上，物体像素进入拟合会明显改变估计的背景。O1 减弱了这个影响。基底本身有真实起伏，所以即使提供已知掩膜，拟合出的平面仍可能带走一部分真实形貌。本实验针对一张合成图、固定掩膜和一阶模型。

## Meeting English

**Question.** Does first-order levelling remove a spatial trend when there is no imposed tilt?

**Design.** I reran the Week 7 fits on two Case 3 inputs with identical objects, genuine substrate corrugation and noise. I switched the known additive tilt on and off. I compared mean subtraction, an all-pixel first-order fit, and a first-order fit restricted to known substrate pixels.

**Result.** With the tilt off, the all-pixel fit still removed a plane with a peak-to-peak range of 9.29 nm. The known-mask fit reduced that range to 1.82 nm. Each plane-fitting method gave the same corrected surface with the imposed tilt on or off, to numerical precision.

**Interpretation.** A first-order fit absorbs the injected plane and any planar trend in the selected heights. Restricting the fit to known substrate pixels reduced the distortion in this case. I used the clean target and a matched cross-section to check what happened to the sample shape.

**How masking works.** A mask selects pixels for fitting. The fitted plane is subtracted across the entire image. O1 uses the known synthetic object map and a height cutoff of 0.500 nm. Week 7’s ML1 uses a pretrained afMLevel U-Net on the observed height map and thresholds its foreground scores at 0.5. The model supplies the pixel selection. Both methods use the same least-squares plane fit. The Week 8 tilt control used the same O1 mask in both runs. [afMLevel model card](https://huggingface.co/Heath-AFM-Lab/afMLevel-mask-unet)

## 复现 / Reproduce

From the Week 8 folder, use the Week 7 Python environment and pass the path to your copy of the existing synthetic Gwyddion archive. The script reuses the Week 7 archive loader and plane fitting code. A fresh environment needs NumPy, Matplotlib and gwyfile for this experiment.

```sh
python run_tilt_control.py "/path/to/case03-1_saved_2026-10-27.gwy"
```

[Python script](run_tilt_control.py) · [Full numerical results](metrics.csv)
