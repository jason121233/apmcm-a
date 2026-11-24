"""打印 frozen-source 溯源戳，供表格/引文标注"本段由哪个产物生成"。

用法::

    python scripts/freeze_stamp.py 求解/问题2/结果/表5_预测.csv
    # % frozen-source: 求解/问题2/结果/表5_预测.csv sha256:<64hex>
    python scripts/freeze_stamp.py 求解/问题2/结果/表5.csv --path 求解/问题2/结果/表5.csv

把这一行粘到 ``\\begin{table}`` / ``\\begin{quote}`` 上方（表前 8 行内）或表体内部；
源文件一变、本段没重新生成，``verify_a`` 的 ``consistency`` 检查就会报 FAIL。
``--path`` 只改注释里显示的路径（相对 论文/ 或项目根），哈希仍按实际文件算；
路径含空格也可以，consistency 以 `` sha256:`` 作路径终止符。
纯手填、没有源文件的表写 ``% frozen-source: manual``，不要伪造哈希。

在项目根目录执行，这样戳里的相对路径才与 consistency 的解析根（论文/ 或项目根）一致。
退出码：0 成功 / 2 源文件不存在或参数错误。
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path


def stamp(path: Path, display: str | None = None) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return f"% frozen-source: {display or path.as_posix()} sha256:{digest}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 frozen-source 溯源戳")
    parser.add_argument("source", help="生成表格/引文的源文件路径")
    parser.add_argument("--path", help="写进注释里的相对路径（默认用传入路径）")
    args = parser.parse_args(argv)
    source = Path(args.source)
    if not source.is_file():
        print(f"源文件不存在: {source}", file=sys.stderr)
        return 2
    print(stamp(source, args.path))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
