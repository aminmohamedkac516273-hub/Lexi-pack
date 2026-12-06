import ast
import io
import tokenize
from pathlib import Path
from typing import Optional


def _ellipsis() -> ast.Expr:
    return ast.Expr(value=ast.Constant(value=Ellipsis))


def _docstring_node(node: ast.AST) -> Optional[ast.stmt]:
    # get_docstring does the isinstance/Constant dance for every Python version
    if ast.get_docstring(node, clean=False) is None:
        return None
    return node.body[0]


class ASTSkeletonizer(ast.NodeTransformer):
    """Replace function bodies with `...`, leave everything else alone."""

    def __init__(self, keep_docstrings: bool = True):
        self.keep_docstrings = keep_docstrings

    def _strip_function(self, node):
        body = [_ellipsis()]
        doc = _docstring_node(node)
        if self.keep_docstrings and doc is not None:
            body.insert(0, doc)
        node.body = body
        # No generic_visit: nested defs live in the body we just discarded.
        return node

    visit_FunctionDef = _strip_function
    visit_AsyncFunctionDef = _strip_function

    def _visit_container(self, node):
        self.generic_visit(node)
        if not self.keep_docstrings and _docstring_node(node) is not None:
            # A class body can't be empty; a module body can.
            fallback = [] if isinstance(node, ast.Module) else [_ellipsis()]
            node.body = node.body[1:] or fallback
        return node

    visit_Module = _visit_container
    visit_ClassDef = _visit_container


def skeletonize_code(source_code: str, keep_docstrings: bool = True) -> Optional[str]:
    """Return the skeleton of `source_code`, or None if it can't be parsed."""
    try:
        tree = ast.parse(source_code)
        tree = ASTSkeletonizer(keep_docstrings).visit(tree)
        return ast.unparse(tree)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        # ValueError covers null bytes; the others cover pathological nesting.
        return None


def read_source(path: Path) -> Optional[str]:
    """Decode a Python file honouring PEP 263 cookies and BOMs; None on failure."""
    try:
        data = path.read_bytes()
        encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
        return data.decode(encoding)
    except (OSError, SyntaxError, LookupError, UnicodeDecodeError):
        return None
