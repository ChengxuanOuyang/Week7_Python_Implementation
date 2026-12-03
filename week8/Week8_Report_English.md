# Week 8 · How does AFM levelling affect measured topography?

**Case 3 · Python implementation · 3 December 2026**

This week I ran a controlled comparison on a synthetic AFM image. I switched the known injected tilt on and off to see what plane levelling would remove in each case. With the tilt off, an all-pixel first-order fit still removed a plane with a **9.29 nm** peak-to-peak range. Restricting the fit to known substrate pixels reduced that range to **1.82 nm** and produced a height profile closer to the clean target.

## 1. Feedback from the previous meeting

| Transcript time | Question raised | Response in this update |
| --- | --- | --- |
| 4:36–7:36 | Which image supplies the oracle and learned masks, and how are pixels selected? | Figure 1 shows which pixels enter the fit and where the correction applies. Section 3 gives the mask source and threshold for O1 and ML1. |
| 7:47–9:22 | How does the learned mask learn? | The ML1 description covers the authors’ U-Net training, our use of fixed weights for inference, and the plane fit that follows. |
| 9:22–10:38 | Can each method be illustrated, with expectations stated before examining the results? Can the code comments explain each step? | Each method has a workflow, expectation, observation and assessment of where it is suitable. The Python comments explain the controls, height alignment and verification. |
| 10:38–11:31 | How do differences between levelling methods explain the changes in topography? | Figure 2 uses the same lateral coordinate for the removed field, corrected profile and signed error, so the effect of the subtraction can be followed at each position. |

The timestamps refer to the previous meeting transcript. The responses describe the work reported here.

## 2. Experimental design and mask schematic

**Observed input = clean target (objects + genuine substrate corrugation) + fixed noise + known injected tilt.** Tilt ON uses the archived observed image. Tilt OFF uses the same clean target and the same noise array with zero injected tilt. Both O1 runs use the same mask. The control measures the spatial trend that a fit estimates when the known tilt is absent.

I reran **M0, M1 and O1** this week. The other methods use Week 7 measurements to explain the roles of pixel selection and polynomial order. The expectations below follow from the operations each method performs and are presented alongside the observations.

![Figure 1. Actual Case 3 oracle mask and extent of correction](case3_mask_schematic.png)

**Figure 1.** Left, the observed height map. Centre, the actual O1 mask. White pixels enter the second fit, and black object pixels are excluded from it. Right, the spatial extent of the subtraction. The fitted plane is subtracted everywhere, so height values above the objects remain available for shape and profile measurements. [Week 7 stage evidence](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/figures/04_stage_evidence.png)

## 3. Methods, expectations and observations

![Workflow overview for the nine methods evaluated](case3_method_schematic.png)

**Workflow overview.** The three methods rerun this week are highlighted in pale green. For a one-stage method, pixel selection applies to that fit. For O1, ML1 and M6a, the mask is used for the correction after the initial plane.

RMSE below is the full-image root-mean-square difference from the clean target after aligning one constant height offset, in nm. The substrate corrugation coefficient comes from a regression on substrate pixels using the known corrugation component. A coefficient near 100% indicates that the amplitude of that component is close to the reference. The matched profiles show how object and substrate shape change locally. [Week 7 metrics](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/metrics_vs_clean.csv)

### M0 · Global mean subtraction

- **Workflow.** Compute the mean of all input pixels and subtract that same value at each pixel.
- **Expectation and observation.** This should only shift the height origin. Tilt OFF gives **0.500 nm** RMSE, mainly from the injected noise. Tilt ON gives **1.386 nm**, which includes the retained tilt. The peak-to-peak range of the removed field is **0.00 nm** in both runs because the correction is constant.
- **Use and limitations.** This is a useful height-offset baseline. It preserves height differences between pixels, including any slope or curvature already in the image.

### M1 · All-pixel first-order plane levelling

- **Workflow.** Fit the plane a + bx + cy using every input pixel and subtract it across the image.
- **Expectation and observation.** The fit can absorb the injected plane and any planar trend already present in the observed heights. With tilt off, the removed plane still spans **9.29 nm** peak to peak. With tilt on, it spans **14.56 nm**. Both runs give **2.631 nm** RMSE.
- **Use and limitations.** The method is simple to implement and check. It is suitable when the background is approximately planar and exposed substrate is well distributed. Large objects or objects concentrated on one side can bias the estimated slopes.

### O1 · Oracle-mask first-order plane levelling

- **Workflow.** Subtract the same initial all-pixel plane as M1. Fit a second first-order plane to the residual heights at known substrate pixels and subtract it everywhere. The archived mask excludes pixels where the known object channel is **above 0.500 nm**. This threshold reproduces the stored mask pixel for pixel. About **83.6%** of the pixels enter the second fit. With a fixed mask, the two subtractions together equal a single first-order fit to the original heights on the selected pixels.
- **Expectation and observation.** Excluding the objects should reduce their effect on the estimated slope. The removed plane spans **1.82 nm** with tilt off and **7.81 nm** with tilt on. Both runs give **0.660 nm** RMSE. Genuine substrate corrugation and noise can still affect the fit.
- **Use and limitations.** The oracle is a synthetic control when object locations are known. The same fitting approach applies to measured images if exposed substrate can be identified independently. In a typical AFM image, the mask must be estimated by hand or by a model.

### ML1 · Learned-mask first-order plane levelling

- **Workflow.** Pass the original observed image, C03–06, to afMLevel’s pretrained MLMask workflow. Its inference preprocessing prepares the image for the U-Net. The program thresholds foreground scores at **0.5**, restores the binary mask to the original image size and cleans up small regions. In Week 7, about **84.9%** of pixels entered the fit. For the actual correction, subtract the same initial all-pixel plane as M1, fit a second plane to the residual using the predicted substrate pixels, and subtract it everywhere. The inference preprocessing acts separately on the network input.
- **Training and inference.** The authors trained the U-Net on real AFM height maps using reference masks derived from manually levelled images. During training, the error between pixel predictions and reference masks updates the weights. For Case 3 we loaded the published weights and held them fixed during inference. The clean target was used to evaluate the corrected image. [afMLevel model card](https://huggingface.co/Heath-AFM-Lab/afMLevel-mask-unet)
- **Expectation and observation.** If the model selects exposed substrate reliably, the result should be close to O1. On the original tilted input in Week 7, ML1 had **0.686 nm** RMSE and O1 had **0.660 nm**. Their substrate corrugation coefficients were about **99.6%** and **99.7%**, respectively.
- **Use and limitations.** A learned mask reduces manual selection when object locations are unknown and the image resembles the model’s training data. Missed objects or incorrectly excluded substrate can change the fit. O1’s **0.500 nm** is a height cutoff, while ML1’s **0.5** is a dimensionless model-score threshold.

### M2 · All-pixel quadratic background subtraction

- **Workflow.** Fit a polynomial of total degree two to all pixels and subtract it across the image. Relative to a plane, the model adds x², xy and y² terms.
- **Expectation and observation.** These terms can describe curvature. Case 3 contains an injected plane, so the extra terms can also absorb genuine structure. In Week 7, RMSE was **3.869 nm**, compared with **2.631 nm** for the all-pixel first-order fit.
- **Use and limitations.** This is suitable when there is evidence of broad scanner-induced bow. The flexible surface can also absorb real shape if objects or genuine corrugation influence the fit.

### M4 · Oracle-mask quadratic background subtraction

- **Workflow.** Fit a quadratic surface directly to the original heights at the same known substrate pixels used by O1. Subtract that surface across the image. The principal change relative to O1 is the fit order.
- **Expectation and observation.** The mask should reduce the influence of objects. The quadratic surface can still absorb genuine substrate corrugation. In Week 7, RMSE was **0.919 nm** and the corrugation coefficient was **82.0%**. O1, using the same mask, gave **0.660 nm** and **99.7%**.
- **Use and limitations.** This is appropriate if substrate can be identified reliably and there is independent evidence for a curved background. Slow genuine variations and background curvature can overlap in scale, so a matched profile or independent reference helps interpret the result.

### M5 · Gwyddion Flatten Base

- **Workflow.** Gwyddion combines automatic masking, facet levelling and polynomial levelling to sharpen the height-distribution peak associated with a flat base. This project uses the archived final image and total removed field.
- **Expectation and observation.** Correcting a truly flat base should concentrate its heights. In Case 3 the substrate has genuine corrugation. The Week 7 output gave a substrate corrugation coefficient of **13.3%** and an RMSE of **1.621 nm**. The sharp purple peak in the manual’s example indicates that many pixels have similar heights. Their spatial locations and the original substrate flatness require other evidence.
- **Use and limitations.** This is useful for protrusions on a substrate expected to be flat. The archived result supports evaluation of the total correction. The intermediate masks and removals are unavailable for a stage-by-stage check. [Gwyddion user guide](https://gwyddion.net/documentation/user-guide-en/leveling-and-background.html)

### M6a · Full afMLevel MLMask workflow

- **Workflow.** Apply the package’s initial all-pixel plane levelling, infer a mask on that levelled image, subtract masked row medians, then fit and subtract a final masked plane. ML1 sends the original observed image to its mask interface. In this example, the archived final fitting masks for ML1 and M6a matched pixel for pixel.
- **Expectation and observation.** Row correction can remove scan-line offsets and can also absorb genuine shape. Case 3 has zero injected line steps. The Week 7 stage figure shows horizontal bands in the removed row field. M6a gave **0.989 nm** RMSE, compared with **0.686 nm** for ML1. The matched masks let us trace that difference to the broader correction workflow, and the stage image shows the spatial pattern of the row subtraction.
- **Use and limitations.** This workflow is suitable when there is evidence of line offsets and enough exposed substrate on each affected row. Genuine variations along the scan direction can contribute to the estimated row correction.

### M6b · Full afMLevel MLBackground workflow

- **Workflow.** Apply the initial all-pixel plane levelling, predict a background height map with the background U-Net, perform a third-order row-wise fit to the predicted background, and subtract the resulting field. This workflow predicts heights directly and uses no foreground mask.
- **Expectation and observation.** The model can describe spatial trends more complex than a plane. Week 7 gave **1.138 nm** RMSE and a **58.6%** substrate corrugation coefficient. The remaining tilt coefficient was about **6.6% in magnitude**. The small remaining tilt coexisted with substantial loss of genuine corrugation.
- **Use and limitations.** This is an option for complex backgrounds when a reference sample or other observation can validate the prediction. Genuine features can enter the predicted background. Examining the removed field and matched profile helps locate that loss. [afMLevel source code](https://github.com/mayatek1/afMLevel)

**M3** is the separate scan-line alignment method in the Week 7 archive. Case 3 contains zero injected line steps, so there is no standalone Case 3 measurement for M3. The row-removal stage of M6a illustrates what a row-wise operation can subtract.

## 4. Reading the results and drawing conclusions

| Week 8 method | Removed field, peak-to-peak OFF / ON (nm) | Clean-target RMSE OFF / ON (nm) |
| --- | ---: | ---: |
| M0 · Global mean subtraction | 0.00 / 0.00 | 0.500 / 1.386 |
| M1 · All-pixel first-order plane | 9.29 / 14.56 | 2.631 / 2.631 |
| O1 · Oracle-mask first-order plane | 1.82 / 7.81 | 0.660 / 0.660 |

![Figure 2. Removed profile, corrected height and signed error with injected tilt off](case3_tilt_control.png)

| Figure 2 | What to look at | Interpretation |
| --- | --- | --- |
| **A · Removed profile** | Follow the orange line at y = 2.500 µm. The zero line shows both the known tilt and the centred M0 correction. | M1 subtracts more on the right than on the left. The teal line stays closer to zero, showing that excluding the foreground reduces the extra slope. |
| **B · Corrected shape** | Compare the two peaks and adjacent substrate at the same positions. | Both objects remain visible. The orange curve sits below the clean target near the right-hand summit and over the substrate to its right. |
| **C · Signed height error** | Positive values indicate a corrected height above the clean target. Negative values indicate a corrected height below it. | The orange curve shifts from positive error on the left to negative error on the right. This connects the slope in A to a shape error. The teal curve stays closer to zero along the profile. |

**Figure update.** The signed-error profile is shown on the same lateral coordinate as the other panels. Heights are in nm. The **9.29 nm** and **1.82 nm** values are peak-to-peak ranges of the full two-dimensional removed fields. Figure 2 shows one cross-section through those fields.

**Why does each method give the same error with tilt on or off?** With a fixed set of fit pixels, adding a first-order plane to the input adds that same plane to the least-squares estimate. Subtracting the fitted plane cancels the injected plane exactly. Any planar trend estimated from the clean target plus noise is still subtracted. A pixelwise check found maximum aligned differences below **10⁻¹² nm** between the ON and OFF outputs of M1 and O1. [Week 8 metrics](metrics.csv)

## 5. Week 7 controlled comparisons and conclusions across both weeks

The Week 7 comparisons below use the same tilted Case 3 input, C03–06, the same clean target and the same rule for aligning a constant height offset. Lower RMSE indicates closer agreement with the clean target across the full image. A substrate corrugation coefficient closer to 100% indicates better preservation of the amplitude of that known component.

| Comparison | What was held fixed and what changed | Observation and interpretation |
| --- | --- | --- |
| **M1 All-pixel plane → O1 Oracle-mask plane → ML1 Learned-mask plane** | Keep first-order least-squares fitting and change pixel selection. M1 versus O1 tests excluding the foreground. O1 versus ML1 tests whether a predicted mask can approach the oracle result. | RMSE was **2.631, 0.660 and 0.686 nm**, respectively. Substrate corrugation coefficients were **95.3%, 99.7% and 99.6%**. Excluding object pixels reduced the error, and the learned mask gave a result close to the oracle in this case. |
| **M1 All-pixel plane → M2 All-pixel quadratic** | Keep all pixels in the fit and increase total polynomial degree. | RMSE rose from **2.631** to **3.869 nm**. The quadratic fit distorted this image more when objects entered the fit and the injected disturbance was planar. |
| **O1 Oracle-mask plane → M4 Oracle-mask quadratic** | Keep the same oracle mask and change only the background model order. | RMSE rose from **0.660** to **0.919 nm**. The corrugation coefficient fell from **99.7%** to **82.0%**. The quadratic surface absorbed more genuine corrugation with the same fit pixels. |
| **ML1 Learned-mask plane → M6a Full MLMask** | The archived initial planes agree to numerical precision and the final fit-pixel masks match exactly on this input. M6a adds masked row-median subtraction before the final plane. | RMSE rose from **0.686** to **0.989 nm** and the corrugation coefficient fell from **99.6%** to **97.1%**. The horizontal bands in the stage figure show where row correction changed the image. |
| **M6a Full MLMask ↔ M6b Full MLBackground** | Keep the input and evaluation fixed. The model output and subsequent corrections both change, so this is a comparison of complete workflows. | RMSE was **0.989 / 1.138 nm**, the corrugation coefficients were **97.1% / 58.6%**, and the magnitudes of the remaining-tilt coefficients were about **34.6% / 6.6%**. M6b left less tilt and removed more genuine corrugation in this case. |

[Week 7 metrics](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/metrics_vs_clean.csv) · [Stage-by-stage removed fields](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/figures/04_stage_evidence.png)

### How ML1, M6a and M6b differ

| Method | Initial subtraction | Model output and its role | Subsequent subtraction |
| --- | --- | --- | --- |
| **ML1 · Learned-mask plane** | M1’s all-pixel first-order plane | The MLMask interface receives the original observed image and applies its inference preprocessing. Its output selects the **pixels used for fitting**. | Fit a remaining first-order plane on the selected pixels and subtract it everywhere. |
| **M6a · Full MLMask** | afMLevel’s initial all-pixel plane | The same pretrained mask model receives the initially levelled image. Its output selects the **pixels used for fitting**. | Subtract masked row medians, then fit and subtract a final masked plane. |
| **M6b · Full MLBackground** | afMLevel’s initial all-pixel plane | A different pretrained model predicts **background height values to subtract**. This workflow uses no foreground mask. | Fit third-order polynomials by row to the predicted background and subtract the result from the initially levelled image. |

**What the comparisons support**

- **Evaluate correction and topography preservation together.** On the tilted input, M0 had **1.386 nm** RMSE. It retained the spatial tilt and still scored below the all-pixel plane’s **2.631 nm**. Gwyddion M5 left a tilt coefficient of only about **4.8% in magnitude**, while its substrate corrugation coefficient was just **13.3%**. Apparent flatness and remaining tilt alone give an incomplete picture of shape preservation.
- **Full-image error and individual objects can tell different parts of the story.** At the left reference summit on the Week 7 profile, the signed errors were about **−0.02 nm** for M6a and **+0.61 nm** for ML1. At the right summit they were **−0.62 nm** and **+0.05 nm**, respectively, and ML1 had lower full-image RMSE. Inspect both summits and the surrounding substrate alongside the global metric. [Fixed-profile summit errors](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/profile_truth_peak_errors.csv)
- **Implementation agreement and shape preservation answer different questions.** In Week 7, the corresponding Python and Gwyddion implementations of M0, M1, M2 and M4 agreed to numerical precision after aligning the height origin. The separate comparison with the clean target assesses whether those operations preserve topography. [Python-versus-Gwyddion comparison](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/tables/python_vs_gwyddion.csv)
- **The Week 8 control explains the all-pixel fit error.** With zero injected tilt, M1 still removed a plane spanning **9.29 nm**, while O1 removed a plane spanning **1.82 nm**. For this input, first-order fitting is the appropriate baseline for comparing pixel selection. Curved or row-wise corrections need independent evidence of those distortions. This result concerns one synthetic image. Whether ML1 selects the same pixels with tilt on and off remains to be checked.

## 6. Reading and running the Python code

| Function | Role in this experiment |
| --- | --- |
| Week 7 `load_archive()` | Reads calibrated heights in nm, genuine corrugation, noise and known tilt. It verifies the synthetic components and oracle mask. |
| Week 7 `fit_surface(height, keep, degree)` | Uses `keep` to select least-squares samples and evaluates the fitted surface at every pixel. |
| Week 8 `run()` | Constructs the two inputs and tracks the initial subtraction and O1’s second subtraction. It aligns the constant height offset for comparison with the clean target and calculates RMSE and peak-to-peak range. |
| Week 8 `write_figure()` and `write_mask_figure()` | Interpolates between the two centre rows to plot across y = 2.500 µm and uses the actual O1 mask to illustrate pixel selection. |
| Week 8 `write_method_schematic()` | Summarises the documented workflows from both weeks in the method schematic. |

Run from the Week 8 folder using the Week 7 Python environment. The analysis requires the existing synthetic Gwyddion archive and the NumPy, Matplotlib and gwyfile packages.

```sh
python run_tilt_control.py "/path/to/case03-1_saved_2026-10-27.gwy"
```

[Week 8 Python script](run_tilt_control.py) · [Week 7 Python implementation](https://github.com/ChengxuanOuyang/Week7_Python_Implementation/blob/main/code/week7_case03.py)

## 7. Meeting summary

> I switched off the known tilt in Case 3 while keeping the objects, substrate corrugation and noise fixed. I expected the all-pixel fit to remove some slope even with the tilt off, because it also sees the objects. It removed a plane with a peak-to-peak range of 9.29 nm. Using the known substrate mask reduced that range to 1.82 nm. The signed residual shows where the all-pixel fit raises the left side and lowers the right side relative to the clean target.
>
> The mask selects which pixels estimate the plane. I subtract the fitted plane everywhere, including over the objects. O1 uses known synthetic object heights and a 0.500 nm cutoff. In Week 7, ML1 used a pretrained U-Net and a probability cutoff of 0.5. The model selected the pixels and least squares estimated the plane. For Week 8, I used a fixed oracle mask in the tilt control.
>
> The Week 7 controls help explain why. At fixed first-order fitting, changing the fit pixels reduced the error. With the same oracle mask, switching to a quadratic fit removed more genuine corrugation. ML1 and M6a used the same fit pixels on this input, and M6a added row correction. M6b instead predicted a background height field and left less tilt, with a larger loss of corrugation.
