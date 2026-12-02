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

## 复现 / Reproduce

From the Week 8 folder, use the Week 7 Python environment and pass the path to your copy of the existing synthetic Gwyddion archive. The script reuses the Week 7 archive loader and plane fitting code. A fresh environment needs NumPy, Matplotlib and gwyfile for this experiment.

```sh
python run_tilt_control.py "/path/to/case03-1_saved_2026-10-27.gwy"
```

[Python script](run_tilt_control.py) · [Full numerical results](metrics.csv)
