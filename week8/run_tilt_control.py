"""Repeat the Week 7 plane fits with the known synthetic tilt switched off."""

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
    data, oracle, _ = load_archive(archive)
    clean, tilt = data["clean"], data["tilt"]
    no_tilt = clean + data["noise"]
    inputs = {"Off": no_tilt, "On": data["observed"]}
    all_pixels = np.ones_like(oracle)
    removals, corrected, metrics = {}, {}, []

    for tilt_state, height in inputs.items():
        first = fit_surface(height, all_pixels, degree=1)
        # O1 fits a second plane to the remaining heights over the oracle
        # substrate, then subtracts it everywhere. This matches Week 7.
        second = fit_surface(height - first, oracle, degree=1)
        fields = {"M0": np.full_like(height, height.mean()), "M1": first, "O1": first + second}
        for method, field in fields.items():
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


def write_figure(clean, removals, corrected):
    # At y = 2.500 µm the stored pixel centres bracket the requested line.
    # Average the two middle rows to evaluate the same y for every curve.
    ny, nx = clean.shape
    x = (np.arange(nx) + 0.5) * 5 / nx

    def profile(height):
        return height[ny // 2 - 1:ny // 2 + 1].mean(axis=0)

    fig, (above, below) = plt.subplots(
        2, 1, figsize=(8.1, 5.8), sharex=True, layout="constrained",
        gridspec_kw={"height_ratios": [1, 1.2]},
    )
    fig.suptitle("Case 3 | What is removed when injected tilt is zero?", fontsize=15)
    colors = {"M1": "#c14b25", "O1": "#087f83"}
    labels = {"M1": "M1 · all pixels", "O1": "O1 · known substrate pixels"}
    above.set_title("A   Removed plane with injected tilt off", loc="left")
    above.axhline(0, color="#333333", linestyle=":", label="True injected tilt (zero)")
    for method, color in colors.items():
        above.plot(x, profile(removals["Off", method]), color=color, lw=2, label=labels[method])
    above.set_ylabel("Centred removal (nm)")
    above.legend(loc="upper left", fontsize=9, frameon=False)

    below.set_title("B   Corrected shape vs clean target at the same location", loc="left")
    below.plot(x, profile(clean), color="#202a32", lw=2, label="Clean target")
    for method, color in colors.items():
        below.plot(x, profile(corrected["Off", method]), color=color, lw=1.6,
                   linestyle="--" if method == "O1" else "-", label=labels[method])
    below.set(xlabel="x at y = 2.500 µm (µm)", ylabel="Aligned height (nm)", xlim=(0, 5))
    below.legend(loc="upper left", fontsize=9, frameon=False)
    for axis in (above, below):
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=0.2)
    fig.savefig(OUTPUT / "case3_tilt_control.png", dpi=190)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Week 7 synthetic Gwyddion archive")
    run(parser.parse_args().archive)
