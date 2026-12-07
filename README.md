# ⚡ lexi-pack

> AST-based codebase distillation engine for Large Language Model context optimization.

`lexi-pack` parses Python source code into an Abstract Syntax Tree (AST), extracts procedural implementation bodies, and generates token-efficient structural skeletons preserving typing semantics, docstrings, and architectural hierarchy.

Developed by **Mohamed Amine Kacimi** (Ifrane, Morocco).

## Key Features
- **AST Node Transformation**: Preserves classes, function signatures, return types, and docstrings while pruning bodies.
- **Empirically Proven**: Reduces LLM context consumption by over **67–73%** across production Python repositories.
- **Single Markdown Context Dump**: Exports entire projects into structured markdown ready for Claude, ChatGPT, or Cursor.

## Installation
```bash
pip install lexipack-ai
