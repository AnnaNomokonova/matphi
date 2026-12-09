#!/usr/bin/env python3
"""Compare harmonic spectra from repeated finger and plectrum WAV recordings."""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks

FILE_RE = re.compile(r"^(finger|plectrum)_\d+\.wav$", re.IGNORECASE)
METHODS = ("finger", "plectrum")


def load_segment(path: Path, start: float, duration: float) -> tuple[int, np.ndarray]:
    sample_rate, data = wavfile.read(path)
    if data.ndim == 2:
        data = data.astype(np.float64).mean(axis=1)
    elif data.ndim != 1:
        raise ValueError(f"Unsupported WAV channel layout in {path}")
    elif np.issubdtype(data.dtype, np.integer):
        data = data.astype(np.float64) / max(abs(np.iinfo(data.dtype).min), np.iinfo(data.dtype).max)
    else:
        data = data.astype(np.float64)

    first = round(start * sample_rate)
    last = first + round(duration * sample_rate)
    if first < 0 or last > len(data) or last <= first:
        raise ValueError(f"Requested segment is outside {path} (length {len(data) / sample_rate:.3f}s)")
    segment = data[first:last]
    segment = segment - np.mean(segment)
    if np.max(np.abs(segment)) == 0:
        raise ValueError(f"Selected segment is silent: {path}")
    return sample_rate, segment


def estimate_fundamental(spectrum: np.ndarray, frequencies: np.ndarray, expected: float | None) -> float:
    if expected is not None:
        return expected
    band = np.flatnonzero((frequencies >= 40) & (frequencies <= 500))
    if len(band) == 0:
        raise ValueError("Selected segment is too short to estimate the fundamental")
    return float(frequencies[band[np.argmax(spectrum[band])]])


def peak_near(spectrum: np.ndarray, frequencies: np.ndarray, target: float) -> tuple[float, float]:
    resolution = frequencies[1] - frequencies[0]
    tolerance = max(1.5 * resolution, target * 0.025)
    indices = np.flatnonzero(np.abs(frequencies - target) <= tolerance)
    if len(indices) == 0:
        return target, 0.0
    index = indices[np.argmax(spectrum[indices])]
    return float(frequencies[index]), float(spectrum[index])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path, help="Directory with finger_NN.wav and plectrum_NN.wav files")
    parser.add_argument("--start", type=float, default=0.15, help="Analysis window start in seconds (default: 0.15)")
    parser.add_argument("--duration", type=float, default=1.0, help="Analysis window duration in seconds (default: 1.0)")
    parser.add_argument("--f0", type=float, help="Expected fundamental in Hz; if omitted, estimate each recording in 40-500 Hz")
    parser.add_argument("--harmonics", type=int, default=10, help="Maximum harmonic number (default: 10)")
    parser.add_argument("--output", type=Path, default=Path("results"), help="Output directory (default: results)")
    args = parser.parse_args()

    if args.start < 0 or args.duration <= 0 or args.harmonics < 1:
        parser.error("--start must be nonnegative; --duration and --harmonics must be positive")
    if args.f0 is not None and args.f0 <= 0:
        parser.error("--f0 must be positive")
    if not args.recordings.is_dir():
        parser.error(f"Recording directory does not exist: {args.recordings}")

    recordings: dict[str, list[Path]] = {method: [] for method in METHODS}
    for path in sorted(args.recordings.glob("*.wav")):
        match = FILE_RE.match(path.name)
        if match:
            recordings[match.group(1).lower()].append(path)
    for method, paths in recordings.items():
        if len(paths) < 2:
            parser.error(f"At least two {method} recordings are required; found {len(paths)}")

    rows: list[dict[str, object]] = []
    plot_data: dict[str, list[tuple[str, np.ndarray, np.ndarray, float]]] = defaultdict(list)
    for method, paths in recordings.items():
        for path in paths:
            sample_rate, segment = load_segment(path, args.start, args.duration)
            window = np.hanning(len(segment))
            spectrum = np.abs(np.fft.rfft(segment * window)) * (2.0 / np.sum(window))
            frequencies = np.fft.rfftfreq(len(segment), d=1.0 / sample_rate)
            f0 = estimate_fundamental(spectrum, frequencies, args.f0)
            _, fundamental_amplitude = peak_near(spectrum, frequencies, f0)
            if fundamental_amplitude <= 0:
                raise ValueError(f"Could not detect the fundamental in {path}; try --f0 or another window")
            plot_data[method].append((path.name, frequencies, spectrum / fundamental_amplitude, f0))
            for harmonic in range(1, args.harmonics + 1):
                target = harmonic * f0
                if target >= sample_rate / 2:
                    break
                peak_frequency, amplitude = peak_near(spectrum, frequencies, target)
                relative_db = 20 * np.log10(max(amplitude, np.finfo(float).tiny) / fundamental_amplitude)
                rows.append({
                    "method": method,
                    "file": path.name,
                    "f0_hz": f"{f0:.3f}",
                    "harmonic": harmonic,
                    "frequency_hz": f"{peak_frequency:.3f}",
                    "amplitude": f"{amplitude:.8g}",
                    "relative_db": f"{relative_db:.3f}",
                })

    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "harmonics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    grouped: dict[tuple[str, int], list[float]] = defaultdict(list)
    for row in rows:
        grouped[(str(row["method"]), int(row["harmonic"]))].append(float(row["relative_db"]))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["method", "harmonic", "mean_relative_db", "sd_relative_db", "n"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for (method, harmonic), values in sorted(grouped.items()):
            writer.writerow({
                "method": method,
                "harmonic": harmonic,
                "mean_relative_db": f"{np.mean(values):.3f}",
                "sd_relative_db": f"{np.std(values, ddof=1):.3f}" if len(values) > 1 else "",
                "n": len(values),
            })

    fig, axis = plt.subplots(figsize=(10, 6))
    for method in METHODS:
        for filename, frequencies, normalized, f0 in plot_data[method]:
            valid = (frequencies >= f0 * 0.5) & (frequencies <= f0 * args.harmonics)
            db = 20 * np.log10(np.maximum(normalized[valid], 1e-8))
            axis.plot(frequencies[valid], db, alpha=0.65, linewidth=1, label=f"{method}: {filename}")
    axis.set(title="Спектры повторов (уровень относительно основного тона)", xlabel="Частота, Гц", ylabel="Уровень, дБ относительно H1")
    axis.set_ylim(-100, 5)
    axis.grid(True, alpha=0.25)
    axis.legend(fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(args.output / "spectra.png", dpi=160)
    print(f"Saved {args.output / 'harmonics.csv'}, {args.output / 'summary.csv'}, and {args.output / 'spectra.png'}")


if __name__ == "__main__":
    main()
