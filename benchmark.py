"""Measure lexipack token savings on bottle and requests; writes benchmark_results.png."""
import io
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from lexipack.metrics import CompressionStats, TokenProfiler  # noqa: E402
from lexipack.parser import read_source, skeletonize_code  # noqa: E402

REPOS = {
    "bottle": "https://github.com/bottlepy/bottle/archive/refs/heads/master.zip",
    "requests": "https://github.com/psf/requests/archive/refs/heads/main.zip",
}
GRAY = "#a8a8a8"
ACCENT = "#2f5d8a"
INK = "#333333"


def download(url: str) -> bytes:
    # GitHub rejects urllib's default user agent from time to time.
    req = urllib.request.Request(url, headers={"User-Agent": "lexipack-benchmark"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def measure(root: Path) -> dict:
    profiler = TokenProfiler()
    original = 0
    kept = stripped = 0
    files = skipped = 0
    for path in sorted(root.rglob("*.py")):
        source = read_source(path)
        with_docs = None if source is None else skeletonize_code(source, True)
        no_docs = None if source is None else skeletonize_code(source, False)
        if with_docs is None or no_docs is None:
            skipped += 1
            continue
        files += 1
        original += profiler.count(source)
        kept += profiler.count(with_docs)
        stripped += profiler.count(no_docs)
    return {
        "files": files,
        "skipped": skipped,
        "docstrings": profiler.stats(original, kept),
        "no_docstrings": profiler.stats(original, stripped),
    }


def plot(results: dict, out: Path) -> None:
    plt.rcParams.update({"font.family": "sans-serif", "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
    names = list(results)
    width = 0.36
    xs = range(len(names))
    series = [("Docstrings kept", "docstrings", GRAY), ("Docstrings stripped", "no_docstrings", ACCENT)]

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    top = 0.0
    for i, (label, key, color) in enumerate(series):
        vals = [results[n][key].reduction_pct for n in names]
        top = max(top, *vals)
        bars = ax.bar([x + (i - 0.5) * width for x in xs], vals, width, label=label, color=color)
        ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=9, color=INK)

    ax.set_xticks(list(xs))
    ax.set_xticklabels(names)
    ax.set_ylim(0, top * 1.15)
    ax.set_ylabel("Tokens removed (%)")
    ax.set_title("lexipack token reduction (cl100k_base)", loc="left", fontsize=11, color=INK)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#999999")
    ax.yaxis.grid(True, color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def fmt(s: CompressionStats) -> str:
    return f"{s.original_tokens:>9,} -> {s.compressed_tokens:>9,}  ({s.reduction_pct:5.1f}%)"


def main() -> None:
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, url in REPOS.items():
            print(f"fetching {name}")
            dest = Path(tmp) / name
            with zipfile.ZipFile(io.BytesIO(download(url))) as zf:
                zf.extractall(dest)
            results[name] = measure(dest)

    for name, r in results.items():
        print(f"\n{name}: {r['files']} files, {r['skipped']} skipped")
        print(f"  docstrings kept      {fmt(r['docstrings'])}")
        print(f"  docstrings stripped  {fmt(r['no_docstrings'])}")

    out = Path(__file__).with_name("benchmark_results.png")
    plot(results, out)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
