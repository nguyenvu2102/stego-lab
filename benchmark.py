# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "numpy==2.5.5",
#   "scipy==1.18.1",
#   "scikit-image==0.26.0",
#   "PyWavelets==1.10.0",
#   "Pillow==13.0.0",
# ]
# ///

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
import subprocess

import numpy as np
from PIL import Image
import pywt
from scipy.fft import dctn, idctn
from skimage import data
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


RATES = (0.005, 0.010, 0.020)
QUALITIES = (90, 75, 50)
METHODS = ("DCT-QIM", "DWT-QIM", "DFT-QIM")
STEP = 8
F5_PASSWORD = "local-dfir-pilot"


def transform_channel(image, method, count, bits=None):
    """Embed into, or read from, the selected real-valued coefficients."""
    h, w = image.shape
    rng = np.random.default_rng(4901)
    image = image.astype(np.float64)

    if method == "DCT-QIM":
        blocks = image.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3)
        coeff = dctn(blocks, axes=(-2, -1), norm="ortho")
        u = np.array([1, 2, 1, 2])
        v = np.array([2, 1, 3, 2])
        positions = rng.choice((h // 8) * (w // 8) * len(u), count, replace=False)
        block, band = np.divmod(positions, len(u))
        row, col = np.divmod(block, w // 8)
        locations = (row, col, u[band], v[band])
    elif method == "DWT-QIM":
        approx, (horizontal, vertical, coeff) = pywt.dwt2(image, "haar")
        positions = rng.choice(coeff.size, count, replace=False)
        locations = np.unravel_index(positions, coeff.shape)
    else:
        coeff = np.fft.fft2(image, norm="ortho")
        fy = np.fft.fftfreq(h)[:, None]
        fx = np.fft.fftfreq(w)[None, :]
        radius = np.hypot(fy, fx)
        # Positive vertical frequencies give one representative per conjugate pair.
        rows, cols = np.where((fy > 0) & (radius >= 0.12) & (radius <= 0.38))
        positions = rng.choice(len(rows), count, replace=False)
        locations = (rows[positions], cols[positions])

    values = coeff[locations].real
    if bits is None:
        return (np.rint(values / STEP).astype(np.int64) % 2).astype(np.uint8)

    # The two quantization lattices use even and odd multiples of STEP.
    updated = STEP * (2 * np.rint((values / STEP - bits) / 2) + bits)
    if method == "DCT-QIM":
        coeff[locations] = updated
        spatial = idctn(coeff, axes=(-2, -1), norm="ortho")
        spatial = spatial.transpose(0, 2, 1, 3).reshape(h, w)
    elif method == "DWT-QIM":
        coeff[locations] = updated
        spatial = pywt.idwt2((approx, (horizontal, vertical, coeff)), "haar")
    else:
        coeff[locations] = updated + 1j * coeff[locations].imag
        row, col = locations
        coeff[-row % h, -col % w] = np.conj(coeff[locations])
        spatial = np.fft.ifft2(coeff, norm="ortho").real
    return np.rint(spatial).clip(0, 255).astype(np.uint8)


def read_gray(path):
    with Image.open(path) as image:
        return np.asarray(image.convert("L"))


def f5(cli, operation, *paths):
    return subprocess.run(
        ["node", str(cli), operation, "-p", F5_PASSWORD, *map(str, paths)],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def make_samples(output, f5_cli):
    covers = output / "covers"
    samples = output / "samples"
    covers.mkdir(parents=True)
    samples.mkdir()
    rng = np.random.default_rng(2312)
    for rate in RATES:
        count = round(rate * 512 * 512 / 8)
        (output / f"payload-{rate:.3f}.bin").write_bytes(rng.bytes(count))

    for name in ("camera", "brick", "grass", "gravel"):
        base = getattr(data, name)()
        assert base.shape == (512, 512) and base.dtype == np.uint8
        clean_png = covers / f"{name}.png"
        Image.fromarray(base).save(clean_png)
        clean_jpg = covers / f"{name}-q95.jpg"
        if f5_cli:
            Image.fromarray(base).save(clean_jpg, quality=95)

        for rate in RATES:
            payload = output / f"payload-{rate:.3f}.bin"
            bits = np.unpackbits(np.frombuffer(payload.read_bytes(), dtype=np.uint8))
            methods = (*METHODS, "F5") if f5_cli else METHODS
            for method in methods:
                group = samples / f"{name}-{rate:.3f}-{method}"
                group.mkdir()
                clean = clean_jpg if method == "F5" else clean_png
                cover = read_gray(clean)
                stego = group / f"stego{clean.suffix}"
                if method == "F5":
                    result = f5(f5_cli, "-e", clean, payload, stego)
                    if result.returncode:
                        raise RuntimeError(f"{group.name}: {result.stderr.strip()}")
                else:
                    pixels = transform_channel(cover, method, bits.size, bits)
                    Image.fromarray(pixels).save(stego)

                stego_pixels = read_gray(stego)
                mse = float(np.mean((cover.astype(np.float64) - stego_pixels) ** 2))
                psnr = peak_signal_noise_ratio(cover, stego_pixels, data_range=255)
                ssim = structural_similarity(cover, stego_pixels, data_range=255)
                for quality in (None, *QUALITIES):
                    channel = "clean" if quality is None else f"JPEG-{quality}"
                    received = stego
                    if quality is not None:
                        received = group / f"jpeg-{quality}.jpg"
                        Image.fromarray(stego_pixels).save(received, quality=quality)
                    extracted = group / f"extracted-{channel}.bin"
                    status = "ok"
                    recovered = b""
                    if method == "F5":
                        result = f5(f5_cli, "-x", received, extracted)
                        if result.returncode:
                            status = "decoder_error"
                        else:
                            recovered = extracted.read_bytes()
                    else:
                        observed = transform_channel(read_gray(received), method, bits.size)
                        recovered = np.packbits(observed).tobytes()
                        extracted.write_bytes(recovered)
                    ber = None
                    if status == "ok":
                        if len(recovered) * 8 == bits.size:
                            observed = np.unpackbits(np.frombuffer(recovered, dtype=np.uint8))
                            ber = float(np.mean(observed != bits))
                        else:
                            status = "length_mismatch"
                    yield {
                        "image": name,
                        "method": method,
                        "target_bpp": rate,
                        "actual_bpp": bits.size / cover.size,
                        "payload_bits": bits.size,
                        "channel": channel,
                        "clean_mse": mse,
                        "clean_psnr_db": float(psnr),
                        "clean_ssim": float(ssim),
                        "extracted_bytes": len(recovered),
                        "decode_status": status,
                        "ber": ber,
                        "exact_recovery": int(ber == 0),
                        "cover_file": clean.relative_to(output).as_posix(),
                        "stego_file": stego.relative_to(output).as_posix(),
                        "received_file": received.relative_to(output).as_posix(),
                    }


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["method"], row["target_bpp"], row["channel"]].append(row)
    for (method, rate, channel), group in groups.items():
        valid_ber = [row["ber"] for row in group if row["ber"] is not None]
        yield {
            "method": method,
            "target_bpp": rate,
            "actual_bpp": group[0]["actual_bpp"],
            "channel": channel,
            "n_images": len(group),
            "mean_clean_mse": mean(row["clean_mse"] for row in group),
            "mean_clean_psnr_db": mean(row["clean_psnr_db"] for row in group),
            "mean_clean_ssim": mean(row["clean_ssim"] for row in group),
            "n_ber_valid": len(valid_ber),
            "mean_ber_when_valid": mean(valid_ber) if valid_ber else None,
            "n_exact_recovery": sum(row["exact_recovery"] for row in group),
        }


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="new directory for samples and CSVs")
    parser.add_argument("--f5-cli", type=Path, help="path to f5stegojs/bin/f5stego")
    args = parser.parse_args()
    if args.f5_cli and not args.f5_cli.is_file():
        parser.error("--f5-cli must point to the JavaScript CLI file")
    if args.output.exists():
        parser.error("use a new output directory")
    rows = list(make_samples(args.output, args.f5_cli))
    write_csv(args.output / "measurements.csv", rows)
    write_csv(args.output / "summary.csv", list(summarize(rows)))
    print(f"Wrote {len(rows)} measurements to {args.output}")


if __name__ == "__main__":
    main()
