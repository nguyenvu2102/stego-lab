# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "numpy==2.5.5",
#   "scipy==1.18.1",
#   "scikit-image==0.26.0",
#   "scikit-learn==1.8.0",
#   "PyWavelets==1.10.0",
#   "Pillow==13.0.0",
# ]
# ///

"""Benchmark a pixel-only steganalysis classifier on matched cover/stego pairs."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from benchmark import METHODS, RATES, f5, read_gray, transform_channel, write_csv


SIZE = 512
FOLDS = 5
SEED = 2312
CLIP = 4
BINS = 2 * CLIP + 1


def features(pixels):
    """Histograms of signed first and second differences and adjacent residual pairs."""
    pixels = pixels.astype(np.int32)
    result = []
    for axis in (0, 1):
        for order in (1, 2):
            residual = np.diff(pixels, n=order, axis=axis)
            residual = residual.clip(-CLIP, CLIP) + CLIP
            hist = np.bincount(residual.ravel(), minlength=BINS)
            result.extend(hist / hist.sum())
            along = residual if axis == 1 else residual.T
            pairs = along[:, :-1] * BINS + along[:, 1:]
            hist = np.bincount(pairs.ravel(), minlength=BINS**2)
            result.extend(hist / hist.sum())
    return np.asarray(result)


def collect_pairs(dataset, f5_cli):
    methods = (*METHODS, "F5") if f5_cli else METHODS
    pairs = defaultdict(list)
    rng = np.random.default_rng(SEED)
    with ZipFile(dataset) as archive, TemporaryDirectory(prefix="dfir-detect-") as temporary:
        temp = Path(temporary)
        names = sorted(name for name in archive.namelist() if name.lower().endswith(".png"))
        if len(names) < FOLDS * 4 or len({Path(name).stem for name in names}) != len(names):
            raise ValueError("expected at least 20 PNG images with unique filenames")
        for index, name in enumerate(names, start=1):
            source = Path(name).stem
            with archive.open(name) as entry, Image.open(entry) as image:
                gray = ImageOps.fit(image.convert("L"), (SIZE, SIZE), Image.Resampling.LANCZOS)
            png_pixels = np.asarray(gray)
            png_features = features(png_pixels)
            if f5_cli:
                jpeg = temp / "cover.jpg"
                gray.save(jpeg, quality=95)
                jpeg_features = features(read_gray(jpeg))

            for rate in RATES:
                byte_count = round(rate * SIZE * SIZE / 8)
                payload = rng.bytes(byte_count)
                bits = np.unpackbits(np.frombuffer(payload, dtype=np.uint8))
                for method in methods:
                    if method == "F5":
                        payload_file = temp / "payload.bin"
                        payload_file.write_bytes(payload)
                        stego = temp / "stego.jpg"
                        stego.unlink(missing_ok=True)
                        result = f5(f5_cli, "-e", jpeg, payload_file, stego)
                        if result.returncode or not stego.is_file():
                            raise RuntimeError(f"{source}, F5 at {rate} bpp: {result.stderr.strip()}")
                        cover_features = jpeg_features
                        stego_pixels = read_gray(stego)
                    else:
                        cover_features = png_features
                        stego_pixels = transform_channel(png_pixels, method, bits.size, bits)
                    pairs[method, rate].append((cover_features, features(stego_pixels)))
            if index % 25 == 0 or index == len(names):
                print(f"Prepared {index}/{len(names)} source images", flush=True)
    return [Path(name).stem for name in names], pairs


def evaluate(sources, pairs):
    splits = list(KFold(FOLDS, shuffle=True, random_state=SEED).split(sources))
    predictions = []
    fold_metrics = []
    summaries = []
    for (method, rate), examples in pairs.items():
        pair_features = np.asarray(examples)
        aucs = []
        for fold, (train, test) in enumerate(splits, start=1):
            train_features = pair_features[train].reshape(2 * len(train), -1)
            test_features = pair_features[test].reshape(2 * len(test), -1)
            train_labels = np.tile([0, 1], len(train))
            test_labels = np.tile([0, 1], len(test))
            model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
            model.fit(train_features, train_labels)
            scores = model.predict_proba(test_features)[:, 1]
            auc = roc_auc_score(test_labels, scores)
            aucs.append(auc)
            fold_metrics.append({
                "method": method, "target_bpp": rate, "fold": fold,
                "n_train_pairs": len(train), "n_test_pairs": len(test), "roc_auc": auc,
            })
            for source_id, (cover_score, stego_score) in zip(test, scores.reshape(-1, 2), strict=True):
                predictions.append({
                    "method": method, "target_bpp": rate, "fold": fold,
                    "source": sources[source_id], "cover_score": cover_score, "stego_score": stego_score,
                })
        summaries.append({
            "method": method, "target_bpp": rate, "n_pairs": len(sources), "folds": FOLDS,
            "mean_roc_auc": float(np.mean(aucs)), "sd_roc_auc": float(np.std(aucs, ddof=1)),
        })
    return summaries, fold_metrics, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="ZIP of source PNGs, e.g. DIV2K_valid_HR.zip")
    parser.add_argument("output", type=Path, help="new directory for detection results")
    parser.add_argument("--f5-cli", type=Path, help="path to f5stegojs/bin/f5stego")
    args = parser.parse_args()
    if not args.dataset.is_file():
        parser.error("dataset ZIP does not exist")
    if args.output.exists():
        parser.error("use a new output directory")
    if args.f5_cli and not args.f5_cli.is_file():
        parser.error("--f5-cli must point to the JavaScript CLI file")
    sources, pairs = collect_pairs(args.dataset, args.f5_cli)
    summaries, folds, predictions = evaluate(sources, pairs)
    args.output.mkdir(parents=True)
    write_csv(args.output / "summary.csv", summaries)
    write_csv(args.output / "folds.csv", folds)
    write_csv(args.output / "predictions.csv", predictions)
    print(f"Evaluated {len(sources)} source images and wrote {len(summaries)} conditions to {args.output}")


if __name__ == "__main__":
    main()
