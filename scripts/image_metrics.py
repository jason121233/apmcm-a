#!/usr/bin/env python3
"""apmcm-a :: image_metrics.py

批处理图像质量指标（PSNR / SSIM / 信息熵 / 平均梯度 / 对比度 / 色彩丰富度）。

用法：
  python image_metrics.py ref.png out.png
  python image_metrics.py --ref REF_DIR --methods dcp=DIR_A ours=DIR_B --csv 指标.csv
  python image_metrics.py --ref REF_DIR --methods a=DIR_A b=DIR_B --json 指标.json
  python image_metrics.py --ref DIR --methods a=DIR --max-val 1 --win 11

退出码：0 正常 / 2 参数或数据错误 / 3 缺依赖（numpy、Pillow）
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover
    print("[FATAL] numpy is required: pip install numpy", file=sys.stderr)
    raise SystemExit(3)

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    print("[FATAL] Pillow is required: pip install pillow", file=sys.stderr)
    raise SystemExit(3)

IMG_EXT = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def load_rgb(path: Path) -> np.ndarray:
    """读图为 uint8 RGB；16 位图按最大值归一到 8 位。"""
    img = Image.open(path)
    if img.mode in ("I;16", "I;16B", "I"):
        arr = np.asarray(img).astype(np.float64)
        m = arr.max() if arr.max() > 0 else 1.0
        img = Image.fromarray((arr / m * 255.0).round().astype(np.uint8))
    return np.asarray(img.convert("RGB"))


def _box(img: np.ndarray, k: int) -> np.ndarray:
    """k×k 均值滤波（积分图，O(1)/像素），要求 k 为奇数。"""
    p = np.pad(img, k // 2, mode="edge")
    cs = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (cs[k:, k:] - cs[:-k, k:] - cs[k:, :-k] + cs[:-k, :-k]) / (k * k)


def psnr(ref: np.ndarray, out: np.ndarray, max_val: float = 255.0) -> float:
    mse = float(np.mean((ref.astype(np.float64) - out.astype(np.float64)) ** 2))
    if mse <= 1e-12:
        return math.inf
    return 10.0 * math.log10(max_val ** 2 / mse)


def ssim_gray(x: np.ndarray, y: np.ndarray, L: float = 255.0, win: int = 7) -> float:
    if win % 2 == 0:
        win += 1
    x = x.astype(np.float64)
    y = y.astype(np.float64)
    mx, my = _box(x, win), _box(y, win)
    sxx = _box(x * x, win) - mx ** 2
    syy = _box(y * y, win) - my ** 2
    sxy = _box(x * y, win) - mx * my
    c1, c2 = (0.01 * L) ** 2, (0.03 * L) ** 2
    num = (2 * mx * my + c1) * (2 * sxy + c2)
    den = (mx ** 2 + my ** 2 + c1) * (sxx + syy + c2)
    return float(np.mean(num / den))

def ssim_rgb(ref: np.ndarray, out: np.ndarray, L: float = 255.0, win: int = 7) -> float:
    return float(np.mean([ssim_gray(ref[..., c], out[..., c], L, win) for c in range(3)]))


def entropy(img: np.ndarray) -> float:
    if img.dtype != np.uint8:
        img = np.clip(img, 0, 255).astype(np.uint8)
    p = np.bincount(img.ravel(), minlength=256).astype(np.float64)
    p = p[p > 0] / img.size
    return float(-(p * np.log2(p)).sum())


def avg_gradient(img: np.ndarray) -> float:
    g = img.mean(axis=2) if img.ndim == 3 else img
    g = g.astype(np.float64)
    gx, gy = np.diff(g, axis=1), np.diff(g, axis=0)
    return float(np.mean(np.sqrt(gx[:-1, :] ** 2 + gy[:, :-1] ** 2)))


def contrast(img: np.ndarray) -> float:
    g = img.mean(axis=2) if img.ndim == 3 else img
    return float(np.std(g.astype(np.float64)))


def colorfulness(rgb: np.ndarray) -> float:
    r, g, b = (rgb[..., i].astype(np.float64) for i in range(3))
    rg, yb = r - g, 0.5 * (r + g) - b
    return float(np.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))


def _align(ref: np.ndarray, out: np.ndarray) -> np.ndarray:
    if ref.shape[:2] != out.shape[:2]:
        out = np.asarray(Image.fromarray(out).resize((ref.shape[1], ref.shape[0]), Image.BILINEAR))
    return out


def evaluate_pair(ref_path: Path, out_path: Path, max_val: float, win: int) -> dict:
    ref_u8, out_u8 = load_rgb(ref_path), load_rgb(out_path)
    out_u8 = _align(ref_u8, out_u8)
    scale = 255.0 if max_val <= 1.5 else 1.0      # max_val=1.0 时先归一到 [0,1]
    ref, out = ref_u8 / scale, out_u8 / scale
    gray = np.asarray(Image.fromarray(out_u8).convert("L"))
    return {
        "image": ref_path.name,
        "psnr_db": psnr(ref, out, max_val),
        "ssim": ssim_rgb(ref, out, L=max_val, win=win),
        "entropy_bit": entropy(gray),
        "avg_gradient": avg_gradient(out_u8),
        "contrast": contrast(out_u8),
        "colorfulness": colorfulness(out_u8),
    }


def collect(directory: Path) -> dict[str, Path]:
    return {p.stem: p for p in sorted(directory.iterdir()) if p.suffix.lower() in IMG_EXT}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Batch image quality metrics for apmcm-a")
    ap.add_argument("ref", nargs="?", help="reference image")
    ap.add_argument("out", nargs="?", help="output image")
    ap.add_argument("--ref", dest="ref_dir", help="reference directory")
    ap.add_argument("--methods", nargs="+", default=[], metavar="NAME=DIR",
                    help="method name and output directory, e.g. dcp=out/dcp ours=out/ours")
    ap.add_argument("--max-val", type=float, default=255.0, help="PSNR dynamic range (255 or 1.0)")
    ap.add_argument("--win", type=int, default=7, help="SSIM window size (odd)")
    ap.add_argument("--csv", help="write per-image CSV")
    ap.add_argument("--json", help="write aggregate JSON")
    args = ap.parse_args(argv)

    if args.ref and args.out:
        if not (Path(args.ref).is_file() and Path(args.out).is_file()):
            print("[ERROR] input files not found", file=sys.stderr)
            return 2
        row = evaluate_pair(Path(args.ref), Path(args.out), args.max_val, args.win)
        print(f"{'PSNR(dB)':>10} {'SSIM':>6} {'Entropy':>8} {'AG':>8} {'Contrast':>9} {'Colorful':>9}")
        print(f"{row['psnr_db']:>10.2f} {row['ssim']:>6.3f} {row['entropy_bit']:>8.2f} "
              f"{row['avg_gradient']:>8.3f} {row['contrast']:>9.2f} {row['colorfulness']:>9.2f}")
        if args.json:
            Path(args.json).write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0

    if not args.ref_dir or not args.methods:
        print("[ERROR] need --ref DIR and --methods NAME=DIR ...", file=sys.stderr)
        return 2

    refs = collect(Path(args.ref_dir))
    if not refs:
        print("[ERROR] no images in reference directory", file=sys.stderr)
        return 2

    records, aggregates = [], {}
    for spec in args.methods:
        if "=" not in spec:
            print(f"[ERROR] bad --methods item: {spec}", file=sys.stderr)
            return 2
        name, directory = spec.split("=", 1)
        outs = collect(Path(directory))
        missing = sorted(set(refs) - set(outs))
        if missing:
            print(f"[WARN] {name}: {len(missing)} reference images have no output "
                  f"(e.g. {missing[0]}); they are skipped")
        rows = [evaluate_pair(refs[k], outs[k], args.max_val, args.win)
                for k in sorted(set(refs) & set(outs))]
        if not rows:
            print(f"[ERROR] {name}: no matched image pairs", file=sys.stderr)
            return 2
        for r in rows:
            r["method"] = name
            records.append(r)
        keys = ["psnr_db", "ssim", "entropy_bit", "avg_gradient", "contrast", "colorfulness"]
        aggregates[name] = {k: {"mean": float(np.mean([r[k] for r in rows])),
                                "std": float(np.std([r[k] for r in rows], ddof=1)) if len(rows) > 1 else 0.0}
                            for k in keys}
        aggregates[name]["n"] = len(rows)

    if args.csv:
        import csv as _csv
        fields = ["method", "image", "psnr_db", "ssim", "entropy_bit",
                  "avg_gradient", "contrast", "colorfulness"]
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = _csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(records)
        print(f"[OK] CSV -> {args.csv}")

    print(f"{'method':<12} {'n':>3} {'PSNR':>8} {'SSIM':>8} {'Entropy':>9} {'AG':>8}")
    for name, agg in aggregates.items():
        print(f"{name:<12} {agg['n']:>3} {agg['psnr_db']['mean']:>8.2f} {agg['ssim']['mean']:>8.3f} "
              f"{agg['entropy_bit']['mean']:>9.2f} {agg['avg_gradient']['mean']:>8.3f}")

    out_json = {"max_val": args.max_val, "ssim_win": args.win,
                "methods": aggregates, "records": records}
    try:
        from scipy.stats import wilcoxon
        baseline = records[0]["method"]
        tests = {}
        for name in list(aggregates)[1:]:
            a = [r["psnr_db"] for r in records if r["method"] == baseline]
            b = [r["psnr_db"] for r in records if r["method"] == name]
            if len(a) == len(b) and len(a) >= 5:
                stat, p = wilcoxon(a, b)
                tests[name] = {"wilcoxon_p": float(p)}
        out_json["wilcoxon"] = tests
    except ImportError:
        out_json["wilcoxon"] = "scipy not installed"

    if args.json:
        Path(args.json).write_text(json.dumps(out_json, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] JSON -> {args.json}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
