#!/usr/bin/env python3
"""Generate ideal-string comparison plots for narrow and broad pluck profiles."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import trapezoid

LENGTH_M = 0.643
FUNDAMENTAL_HZ = 329.63
PLUCK_FRACTION = 0.2
MAX_DISPLACEMENT_M = 0.001
N_MODES = 800
PROFILE_WIDTHS_M = (0.001, 0.020)


def profile(x: np.ndarray, center: float, width: float, kind: str) -> np.ndarray:
    distance = np.abs(x - center)
    inside = distance <= width / 2
    result = np.zeros_like(x)
    if kind == "triangle":
        result[inside] = MAX_DISPLACEMENT_M * (1 - 2 * distance[inside] / width)
    else:
        result[inside] = MAX_DISPLACEMENT_M * (
            1 + np.cos(2 * np.pi * distance[inside] / width)
        ) / 2
    return result


def modal_coefficients(x: np.ndarray, y0: np.ndarray, modes: np.ndarray) -> np.ndarray:
    basis = np.sin(np.pi * modes[:, None] * x[None, :] / LENGTH_M)
    return (2 / LENGTH_M) * trapezoid(basis * y0[None, :], x, axis=1)


def plot_profiles_and_motion(output_dir: Path, modes: np.ndarray,
                             coefficients: dict[str, np.ndarray],
                             widths: dict[str, float]) -> None:
    center = PLUCK_FRACTION * LENGTH_M
    local_x = np.linspace(center - 0.025, center + 0.025, 3001)
    times = np.linspace(0, 0.0001, 300)
    x_motion = np.linspace(center - 0.07, center + 0.07, 1201)
    motion_modes = modes
    basis = np.sin(
        np.pi * motion_modes[:, None] * x_motion[None, :] / LENGTH_M
    )

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), constrained_layout=True)
    for label, kind in (("Узкое, треугольное (1 мм)", "triangle"),
                        ("Широкое, плавное (20 мм)", "cosine")):
        width = widths[label]
        local_profile = profile(local_x, center, width, kind)
        axes[0].plot((local_x - center) * 1000, local_profile * 1000, label=label)

        phase = np.cos(
            2 * np.pi * FUNDAMENTAL_HZ * motion_modes[:, None] * times[None, :]
        )
        motion = (coefficients[label][:, None] * phase).T @ basis
        image = axes[1 if kind == "triangle" else 2].pcolormesh(
            (x_motion - center) * 1000,
            times * 1000,
            motion / MAX_DISPLACEMENT_M,
            shading="auto",
            cmap="RdBu_r",
            vmin=-1,
            vmax=1,
        )
        axes[1 if kind == "triangle" else 2].set_title(label)
        axes[1 if kind == "triangle" else 2].set_xlabel(
            "Координата относительно точки щипка, мм"
        )
        axes[1 if kind == "triangle" else 2].set_xlim(-70, 70)
        axes[1 if kind == "triangle" else 2].set_ylabel("Время после отпускания, мс")

    axes[0].set_title("Начальные профили")
    axes[0].set_xlabel("Координата относительно точки щипка, мм")
    axes[0].set_xlim(-25, 25)
    axes[0].set_ylabel("Смещение, мм")
    axes[0].legend(fontsize=8)
    colorbar = fig.colorbar(image, ax=axes[1:], shrink=0.86)
    colorbar.set_label("Смещение / максимальное начальное смещение")
    fig.savefig(output_dir / "model-profiles-and-motion.png", dpi=180)
    plt.close(fig)


def plot_spectra_and_modes(output_dir: Path, modes: np.ndarray,
                           coefficients: dict[str, np.ndarray]) -> None:
    frequencies = modes * FUNDAMENTAL_HZ
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
    for label, values in coefficients.items():
        relative = np.abs(values / values[0])
        levels_db = 20 * np.log10(np.maximum(relative, 1e-8))
        axes[0].plot(modes[:80], levels_db[:80], linewidth=1.2, label=label)
    axes[0].set_xlim(1, 80)
    axes[0].set_ylim(-100, 5)
    axes[0].set_xlabel("Номер моды n")
    axes[0].set_ylabel("Уровень, дБ относительно первой моды")
    axes[0].set_title("Расчётный модальный спектр")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend(fontsize=8)

    axes[1].plot(modes[:20], frequencies[:20], "o-")
    axes[1].set_xlabel("Номер моды n")
    axes[1].set_ylabel("Частота, Гц")
    axes[1].set_title("Собственные частоты идеальной струны")
    axes[1].grid(True, alpha=0.25)
    fig.savefig(output_dir / "model-spectrum-and-frequencies.png", dpi=180)
    plt.close(fig)


def save_coefficients(output_dir: Path, modes: np.ndarray,
                      coefficients: dict[str, np.ndarray]) -> None:
    with (output_dir / "model-coefficients.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["mode", "frequency_hz", "profile", "amplitude_relative_to_h1", "level_db"]
        )
        for label, values in coefficients.items():
            relative = np.abs(values / values[0])
            for mode, amplitude in zip(modes, relative):
                writer.writerow(
                    [
                        int(mode),
                        f"{mode * FUNDAMENTAL_HZ:.3f}",
                        label,
                        f"{amplitude:.8g}",
                        f"{20 * np.log10(max(amplitude, 1e-8)):.3f}",
                    ]
                )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("docs/figures"),
        help="Directory for generated figures and coefficient CSV",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    x = np.linspace(0, LENGTH_M, 32769)
    center = PLUCK_FRACTION * LENGTH_M
    modes = np.arange(1, N_MODES + 1)
    cases = (
        ("Узкое, треугольное (1 мм)", PROFILE_WIDTHS_M[0], "triangle"),
        ("Широкое, плавное (20 мм)", PROFILE_WIDTHS_M[1], "cosine"),
    )
    coefficients: dict[str, np.ndarray] = {}
    widths: dict[str, float] = {}
    for label, width, kind in cases:
        y0 = profile(x, center, width, kind)
        widths[label] = width
        coefficients[label] = modal_coefficients(x, y0, modes)

    plot_profiles_and_motion(args.output_dir, modes, coefficients, widths)
    plot_spectra_and_modes(args.output_dir, modes, coefficients)
    save_coefficients(args.output_dir, modes, coefficients)
    print(f"Generated model plots and coefficients in {args.output_dir}")


if __name__ == "__main__":
    main()
