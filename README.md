# lexi-pack

Pasting a whole repository into an LLM burns the context window on function bodies the model mostly doesn't need to see. lexi-pack parses each file with `ast`, replaces every function body with `...`, and writes the result to one Markdown file, leaving signatures, classes, decorators, annotations, imports and module-level assignments intact.

## Install

    pip install -e .

Requires Python 3.9 or newer (`ast.unparse`).

## Usage

    lexipack [TARGET_PATH] [-o OUTPUT_FILE] [--no-docstrings]

`TARGET_PATH` is a directory or a single `.py` file and defaults to `.`. Output goes to `lexi_context.md` unless you say otherwise. Directories named `.git`, `__pycache__`, `.venv`, `venv`, `node_modules`, `build` and `dist` are skipped. Files that fail to parse or decode are skipped and listed at the end.

    $ lexipack src/ -o context.md

      file              original   compressed   saved      %
     ------------------------------------------------------
      app.py               3,412          901   2,511   73.6
      db/models.py         2,087          764   1,323   63.4
      db/session.py          958          402     556   58.0
      utils.py             1,640          377   1,263   77.0

    4 files, 5,653 of 8,097 tokens saved (69.8%), written to context.md

Each file lands in the output as a `## relative/path.py` header followed by a fenced `python` block. Token counts use tiktoken's `cl100k_base` and measure the code only, not the Markdown wrapper.

Pass `--no-docstrings` to drop docstrings too, including module and class docstrings.

## What it does to code

Before:

```python
import httpx


class Client:
    """Thin HTTP client."""

    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self._http = httpx.AsyncClient(base_url=base_url, timeout=timeout)

    @property
    def host(self) -> str:
        """Hostname without scheme."""
        return self.base_url.split("//", 1)[-1]

    async def get(self, path: str) -> dict:
        """Fetch JSON from `path`."""
        resp = await self._http.get(path)
        resp.raise_for_status()
        return resp.json()
```

After:

```python
import httpx

class Client:
    """Thin HTTP client."""

    def __init__(self, base_url: str, timeout: float=5.0) -> None:
        ...

    @property
    def host(self) -> str:
        """Hostname without scheme."""
        ...

    async def get(self, path: str) -> dict:
        """Fetch JSON from `path`."""
        ...
```

## Caveats

- The output goes through `ast.unparse`, so comments are dropped and formatting is normalized.
- Functions nested inside other functions disappear along with the outer body.
- Only Python 3 syntax that your running interpreter can parse is supported.

## Benchmark

`benchmark.py` downloads the `master` branch of bottle and the `main` branch of requests from GitHub, runs the same logic over every `.py` file with and without docstrings, and writes `benchmark_results.png`. It needs network access and matplotlib.

    pip install -e ".[benchmark]"
    python benchmark.py

Per-repository numbers are also printed to stdout. They change as upstream changes, so none are recorded here.
