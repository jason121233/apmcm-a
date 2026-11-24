"""问题 X 求解脚本骨架（apmcm-a）

复制到 求解/问题X/问题X_求解.py，然后：
1. 填 solve() 里的模型；
2. 保持 main() 的产物路径不变（结果/*.csv、图片/*.png）；
3. 实际运行：python 问题X_求解.py，确认退出码为 0 且产物非空；
4. solve() 返回 {'metrics': {...}, 'curves': {...}, 'xlabel': '...', 'ylabel': '...'}：
   metrics 的值写成 x、(x, "dB") 或 {"value": x, "unit": "dB"}，单位列不留空（无量纲写 "[-]"）；
   curves 为 {曲线名: y 数组}；轴标签必须带单位；图内不设标题。

A5 离散题：结果另写 结果/路线.csv 或 结果/排产.csv，图片出 路径.png / 甘特图.png。
依赖：numpy 必需；matplotlib 可选（缺失时用 Pillow 画简易折线图，保证门禁能拿到 PNG）。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

try:                                # DSH runtime 等精简环境可能没有 matplotlib
    import matplotlib
    matplotlib.use("Agg")           # 无界面环境必须；否则 savefig 可能卡住
    import matplotlib.pyplot as plt
    HAS_MPL = True
except ImportError:
    plt = None
    HAS_MPL = False

SEED = 42
rng = np.random.default_rng(SEED)
HERE = Path(__file__).resolve().parent
RESULT_DIR = HERE / "结果"
FIG_DIR = HERE / "图片"


def solve(data: dict) -> dict:
    """核心模型：返回 {'metrics': {...}, 'curves': {...}}。"""
    raise NotImplementedError("在此实现你的模型；不要保留 empty 返回")


def _plot_with_mpl(out: dict) -> None:
    """门禁/草图用图：图内不设标题（标题交给 LaTeX \\caption）；轴标签带单位：out 可给 'xlabel'/'ylabel'。"""
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    for name, y in out.get("curves", {}).items():
        ax.plot(np.asarray(y), label=name, linewidth=1.2)
    if out.get("curves"):
        ax.legend(frameon=False)
    else:
        ax.text(0.5, 0.5, "no curve", ha="center", va="center")
    ax.set_xlabel(out.get("xlabel", "x"))
    ax.set_ylabel(out.get("ylabel", "y"))
    fig.savefig(FIG_DIR / "曲线.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def _plot_with_pil(out: dict) -> None:
    """matplotlib 缺失时的兜底：手绘坐标框 + 折线，仅供门禁与草图，正式论文图请装 matplotlib。"""
    from PIL import Image, ImageDraw

    width, height, pad = 1600, 1000, 120
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle([pad, pad, width - pad, height - pad], outline="#333333", width=2)
    colors = ["#0072B2", "#D55E00", "#009E73", "#CC79A7"]
    ys = [np.asarray(y, dtype=float) for y in out.get("curves", {}).values()]
    if ys:
        lo = min(float(np.min(y)) for y in ys)
        hi = max(float(np.max(y)) for y in ys)
        if hi == lo:
            hi = lo + 1.0
        for i, (name, y) in enumerate(out["curves"].items()):
            arr = np.asarray(y, dtype=float)
            n = max(len(arr), 1)
            pts = [
                (
                    pad + j * (width - 2 * pad) / max(n - 1, 1),
                    height - pad - (v - lo) / (hi - lo) * (height - 2 * pad),
                )
                for j, v in enumerate(arr)
            ]
            if len(pts) == 1:
                pts.append((pts[0][0] + 1, pts[0][1]))
            draw.line(pts, fill=colors[i % len(colors)], width=4)
            draw.text((pad + 12, pad + 12 + 24 * i), str(name), fill=colors[i % len(colors)])
    else:
        draw.text((width // 2 - 40, height // 2), "no curve", fill="#666666")
    img.save(FIG_DIR / "曲线.png", dpi=(300, 300))


def save_outputs(out: dict) -> None:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    metrics = out["metrics"]
    with open(RESULT_DIR / "指标.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value", "unit"])
        for k, v in metrics.items():
            # 指标值可以写成 x、(x, "dB") 或 {"value": x, "unit": "dB"}；单位列不要留空（无量纲写 "[-]"）
            if isinstance(v, dict):
                v, unit = v.get("value"), str(v.get("unit", ""))
            elif isinstance(v, (tuple, list)) and len(v) == 2:
                v, unit = v[0], str(v[1])
            else:
                unit = ""
            w.writerow([k, v, unit])

    if HAS_MPL:
        _plot_with_mpl(out)
    else:
        _plot_with_pil(out)

    with open(RESULT_DIR / "本次运行.json", "w", encoding="utf-8") as f:
        json.dump({"seed": SEED, "metrics": metrics}, f, ensure_ascii=False, indent=2)


def main() -> int:
    data = {}                     # 读附件：pd.read_csv / PIL.Image.open / np.load ...
    out = solve(data)
    save_outputs(out)
    print(f"saved to {RESULT_DIR} and {FIG_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
