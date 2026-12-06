from pathlib import Path
from typing import Iterator, List, Tuple

import click
from rich import box
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from . import __version__
from .metrics import CompressionStats, TokenProfiler
from .parser import read_source, skeletonize_code

IGNORED_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist"}


def iter_python_files(root: Path) -> Iterator[Path]:
    if root.is_file():
        if root.suffix == ".py":
            yield root
        return
    try:
        entries = sorted(root.iterdir())
    except OSError:
        return
    for entry in entries:
        if entry.is_dir():
            # Symlinked dirs are skipped to avoid cycles.
            if entry.name not in IGNORED_DIRS and not entry.is_symlink():
                yield from iter_python_files(entry)
        elif entry.suffix == ".py":
            yield entry


def fence_for(code: str) -> str:
    fence = "```"
    while fence in code:
        fence += "`"
    return fence


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("target_path", default=".", type=click.Path(exists=True, path_type=Path))
@click.option("-o", "--output", default="lexi_context.md", show_default=True,
              type=click.Path(dir_okay=False, path_type=Path), help="Markdown file to write.")
@click.option("--no-docstrings", is_flag=True, help="Drop docstrings as well as bodies.")
@click.version_option(__version__, prog_name="lexipack")
def main(target_path: Path, output: Path, no_docstrings: bool) -> None:
    """Strip Python function bodies down to `...` to shrink LLM context."""
    console = Console()
    profiler = TokenProfiler()
    base = target_path if target_path.is_dir() else target_path.parent
    out_resolved = output.resolve()

    sections: List[Tuple[str, str]] = []
    rows: List[Tuple[str, CompressionStats]] = []
    skipped: List[str] = []

    for path in iter_python_files(target_path):
        if path.resolve() == out_resolved:
            continue
        rel = path.relative_to(base).as_posix()
        source = read_source(path)
        skeleton = None if source is None else skeletonize_code(source, not no_docstrings)
        if skeleton is None:
            skipped.append(rel)
            continue
        sections.append((rel, skeleton))
        rows.append((rel, profiler.compare(source, skeleton)))

    if not rows:
        raise click.ClickException(f"no parseable Python files under {target_path}")

    with output.open("w", encoding="utf-8") as fh:
        for rel, code in sections:
            fence = fence_for(code)
            fh.write(f"## {rel}\n\n{fence}python\n{code}\n{fence}\n\n")

    table = Table(box=box.SIMPLE, header_style="bold", pad_edge=False)
    table.add_column("file", overflow="fold")
    for name in ("original", "compressed", "saved"):
        table.add_column(name, justify="right")
    table.add_column("%", justify="right", style="green")
    for rel, s in rows:
        table.add_row(escape(rel), f"{s.original_tokens:,}", f"{s.compressed_tokens:,}",
                      f"{s.saved_tokens:,}", f"{s.reduction_pct:.1f}")
    console.print(table)

    total = profiler.stats(sum(s.original_tokens for _, s in rows),
                           sum(s.compressed_tokens for _, s in rows))
    console.print(f"[dim]{len(rows)} files, {total.saved_tokens:,} of "
                  f"{total.original_tokens:,} tokens saved ({total.reduction_pct:.1f}%), "
                  f"written to {escape(str(output))}[/dim]")
    if skipped:
        console.print(f"[dim]skipped {len(skipped)} (syntax error or undecodable): "
                      f"{escape(', '.join(skipped))}[/dim]")


if __name__ == "__main__":
    main()
