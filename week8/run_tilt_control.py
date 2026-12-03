"""Run the Case 3 tilt control and export the figures used in the meeting notes.

Week 7 provides the archive loader and least-squares fitting function. This
script holds the clean target, noise and oracle pixel selection fixed while
switching only the known additive tilt. Measurements use nanometres.
"""

import argparse
import csv
from pathlib import Path
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUTPUT = Path(__file__).resolve().parent
WEEK7_CODE_LOCATIONS = (
    OUTPUT.parent / "code",
    OUTPUT.parent / "week7-github-review" / "code",
    OUTPUT.parent / "week7" / "Week7_Python_Implementation" / "01_code",
)
week7_code = next(
    (directory for directory in WEEK7_CODE_LOCATIONS if (directory / "week7_case03.py").is_file()),
    None,
)
if week7_code is None:
    raise SystemExit("Place the Week 7 Python files in a code/ folder next to the Week 8 folder.")
sys.path.insert(0, str(week7_code))
from week7_case03 import centred, fit_surface, load_archive


def run(archive):
    """Export the evidence for M0 (offset), M1 (all pixels) and O1 (oracle)."""
    data, oracle, _ = load_archive(archive)
    clean, tilt = data["clean"], data["tilt"]
    # Reuse the same archived noise array in both inputs. The loader already
    # checks that the saved observed image equals clean + tilt + noise.
    no_tilt = clean + data["noise"]
    inputs = {"Off": no_tilt, "On": data["observed"]}
    all_pixels = np.ones_like(oracle)
    removals, corrected, metrics = {}, {}, []

    for tilt_state, height in inputs.items():
        # Fit the intercept and two spatial slopes on every pixel. This is
        # the entire M1 correction, and the first stage of O1.
        first = fit_surface(height, all_pixels, degree=1)
        # O1 fits a second plane to the remaining heights over the oracle
        # substrate, then subtracts it everywhere. This matches Week 7.
        second = fit_surface(height - first, oracle, degree=1)
        # The mask gates the fit, so both planes are evaluated across the
        # entire image, including the objects that were excluded from O1.
        fields = {"M0": np.full_like(height, height.mean()), "M1": first, "O1": first + second}
        for method, field in fields.items():
            # Offset alignment removes only the mean error relative to the
            # clean target. Residual slopes and shape errors stay measurable.
            # This alignment is for evaluation and plots, after levelling.
            residual = centred(height - field - clean)
            removals[tilt_state, method] = centred(field)
            corrected[tilt_state, method] = clean + residual
            metrics.append({
                "injected_tilt": tilt_state,
                "method": method,
                "removed_peak_to_peak_nm": np.ptp(field),
                "aligned_rmse_vs_clean_nm": np.sqrt(np.mean(residual**2)),
            })

    for method in ("M1", "O1"):
        # Adding a plane shifts the fitted plane by precisely that amount.
        # This check covers every pixel, including those excluded by the mask.
        np.testing.assert_allclose(
            removals["On", method] - removals["Off", method],
            centred(tilt), atol=1e-8, rtol=0,
        )
        np.testing.assert_allclose(
            corrected["On", method], corrected["Off", method], atol=1e-8, rtol=0,
        )

    for method in ("M0", "M1", "O1"):
        error = np.max(np.abs(corrected["On", method] - corrected["Off", method]))
        print(f"{method} max aligned output change (nm): {error:.9g}")

    with (OUTPUT / "metrics.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(metrics[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics)
    write_figure(clean, removals, corrected)
    write_mask_figure(data["observed"], oracle)
    write_method_schematic()


def write_figure(clean, removals, corrected):
    """Show removal, final height and signed error along one common line."""
    # At y = 2.500 µm the stored pixel centres bracket the requested line.
    # Average the two middle rows to evaluate the same y for every curve.
    ny, nx = clean.shape
    x = (np.arange(nx) + 0.5) * 5 / nx

    def profile(height):
        return height[ny // 2 - 1:ny // 2 + 1].mean(axis=0)

    fig, (above, middle, below) = plt.subplots(
        3, 1, figsize=(8.4, 7.7), sharex=True, layout="constrained",
        gridspec_kw={"height_ratios": [1, 1.2, 1]},
    )
    fig.suptitle("Case 3 | What is removed when injected tilt is zero?", fontsize=15)
    colors = {"M1": "#c14b25", "O1": "#087f83"}
    labels = {"M1": "M1 · all pixels", "O1": "O1 · known substrate pixels"}
    above.set_title("A   Removed plane with injected tilt off", loc="left")
    above.axhline(0, color="#333333", linestyle=":", label="True tilt and centred M0 removal")
    for method, color in colors.items():
        above.plot(x, profile(removals["Off", method]), color=color, lw=2,
                   linestyle="--" if method == "O1" else "-", label=labels[method])
    above.set_ylabel("Centred removal (nm)")
    above.legend(loc="upper left", fontsize=9, frameon=False)

    middle.set_title("B   Corrected shape at the same location", loc="left")
    middle.plot(x, profile(clean), color="#202a32", lw=2, label="Clean target")
    below.set_title("C   Signed height error relative to the clean target", loc="left")
    below.axhline(0, color="#333333", linestyle=":")
    for method, color in colors.items():
        line_style = "--" if method == "O1" else "-"
        middle.plot(x, profile(corrected["Off", method]), color=color, lw=1.6,
                    linestyle=line_style)
        below.plot(x, profile(corrected["Off", method] - clean), color=color, lw=1.6,
                   linestyle=line_style)
    middle.set_ylabel("Aligned height (nm)")
    middle.legend(loc="upper left", fontsize=9, frameon=False)
    below.set(xlabel="x (µm) along y = 2.500 µm", ylabel="Signed error (nm)", xlim=(0, 5))
    for axis in (above, middle, below):
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=0.2)
    fig.savefig(OUTPUT / "case3_tilt_control.png", dpi=190)
    plt.close(fig)


def write_method_schematic():
    """Draw the documented operation order without rerunning Week 7 methods."""
    rows = [
        ("M0  Mean subtraction", "Subtract global mean", "All pixels", "—"),
        ("M1  All-pixel plane", "Subtract first-order plane", "All pixels", "—"),
        ("O1  Oracle-mask plane", "Subtract all-pixel plane", "Known substrate", "Remaining plane"),
        ("ML1  Learned-mask plane", "Subtract all-pixel plane", "U-Net mask from input", "Remaining plane"),
        ("M2  All-pixel quadratic", "Subtract quadratic surface", "All pixels", "—"),
        ("M4  Oracle-mask quadratic", "Subtract quadratic surface", "Known substrate", "—"),
        ("M5  Flatten Base", "Automatic flattening (archived)", "Automatic mask", "Internal stages unavailable"),
        ("M6a  Full MLMask", "Subtract initial plane", "U-Net mask from levelled image", "Row medians → plane"),
        ("M6b  Full MLBackground", "Subtract initial plane", "Direct background prediction", "Row-fitted background"),
    ]
    fig, axis = plt.subplots(figsize=(11.2, 4.0), layout="constrained")
    axis.set_axis_off()
    axis.set_title("Case 3 | What is subtracted and which pixels estimate it",
                   loc="left", fontsize=14, fontweight="bold", pad=12)
    table = axis.table(
        cellText=rows, colLabels=["Method", "First operation", "Pixel selection", "Later subtraction"],
        cellLoc="left", colLoc="left", colWidths=[0.24, 0.26, 0.27, 0.23], bbox=[0, 0, 1, 1],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9.6)
    for (row, column), cell in table.get_celld().items():
        cell.set_edgecolor("white")
        cell.PAD = 0.045
        if row == 0:
            cell.set_facecolor("#25586b")
            cell.set_text_props(color="white", weight="bold")
        elif rows[row - 1][0].split()[0] in {"M0", "M1", "O1"}:
            cell.set_facecolor("#e1f0ee")
        else:
            cell.set_facecolor("#f2f5f7" if row % 2 else "#eaf0f3")
        if row > 0 and column == 0:
            cell.set_text_props(weight="bold")
    fig.savefig(OUTPUT / "case3_method_schematic.png", dpi=180)
    plt.close(fig)


def write_mask_figure(observed, oracle):
    """Show which measured pixels O1 uses and where it applies the fit."""
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.5), layout="constrained")
    fig.suptitle("Case 3 | Fit on selected pixels, subtract across the image",
                 fontsize=13)
    extent = (0, 5, 5, 0)
    image = axes[0].imshow(observed, extent=extent, cmap="cividis")
    axes[0].set_title("1   Observed heights")
    fig.colorbar(image, ax=axes[0], label="nm", shrink=0.66)
    axes[1].imshow(oracle, extent=extent, cmap="gray", vmin=0, vmax=1)
    axes[1].set_title("2   O1 oracle mask")
    axes[1].set_xlabel("White fits · black is excluded")
    # The correction reaches all pixels, while the mask in panel 2 applies
    # only to the least-squares calculation of O1's second plane.
    axes[2].imshow(np.ones_like(oracle), extent=extent, cmap="Blues", vmin=0, vmax=2)
    axes[2].set_title("3   Subtract across the image")
    axes[2].text(2.5, 2.5, "Every pixel\nreceives the correction",
                 ha="center", va="center", fontsize=11, color="#132942")
    for axis in axes:
        axis.set_xticks([0, 2.5, 5])
        axis.set_yticks([0, 2.5, 5])
        axis.tick_params(labelsize=8)
    axes[0].set(xlabel="x (µm)", ylabel="y (µm)")
    fig.savefig(OUTPUT / "case3_mask_schematic.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Week 7 synthetic Gwyddion archive")
    run(parser.parse_args().archive)
