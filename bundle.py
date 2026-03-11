"""
Python CodinGame Compactor
Bundles a multi-file Python project into a single file for CodinGame submission.

Usage:
    python bundle.py
    python bundle.py --src src --entry main.py --out bundle.py

Behaviour:
    1. Starts from the entry file (default: src/main.py)
    2. Recursively resolves local imports (from .module import ... / from package.module import ...)
    3. Topologically sorts files (dependencies first)
    4. Strips local import lines, keeps stdlib/third-party imports
    5. Outputs a single concatenated Python file

Windows-compatible: uses only Python stdlib, no bash/unix dependencies.
"""

import argparse
import ast
import os
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bundle Python project into a single file for CodinGame.")
    parser.add_argument("--src", default="src", help="Source directory (default: src)")
    parser.add_argument("--entry", default="main.py", help="Entry point file relative to src (default: main.py)")
    parser.add_argument("--out", default="bundle.py", help="Output bundle file (default: bundle.py)")
    return parser.parse_args()


def get_local_imports(filepath: Path, src_dir: Path) -> list[str]:
    """
    Parse a Python file's AST and return a list of local module paths (relative to src_dir)
    that are imported via 'from X import Y' or 'import X'.

    A module is considered "local" if its corresponding .py file exists under src_dir.
    """
    try:
        source = filepath.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(filepath))
    except (SyntaxError, UnicodeDecodeError) as e:
        print(f"  WARNING: Could not parse {filepath}: {e}", file=sys.stderr)
        return []

    file_dir = filepath.parent
    local_imports: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module is None:
                continue

            # Handle relative imports (from .foo import bar, from ..foo import bar)
            if node.level and node.level > 0:
                # Relative import — resolve from current file's directory
                base = file_dir
                for _ in range(node.level - 1):
                    base = base.parent
                module_path = base / node.module.replace(".", os.sep)
            else:
                # Absolute import — resolve from src root
                module_path = src_dir / node.module.replace(".", os.sep)

            # Check if it's a module file (.py) or a package (__init__.py)
            if module_path.with_suffix(".py").is_file():
                rel = module_path.with_suffix(".py").relative_to(src_dir)
                local_imports.append(str(rel))
            elif (module_path / "__init__.py").is_file():
                rel = (module_path / "__init__.py").relative_to(src_dir)
                local_imports.append(str(rel))

        elif isinstance(node, ast.Import):
            for alias in node.names:
                module_path = src_dir / alias.name.replace(".", os.sep)
                if module_path.with_suffix(".py").is_file():
                    rel = module_path.with_suffix(".py").relative_to(src_dir)
                    local_imports.append(str(rel))
                elif (module_path / "__init__.py").is_file():
                    rel = (module_path / "__init__.py").relative_to(src_dir)
                    local_imports.append(str(rel))

    return local_imports


def resolve_deps(entry: str, src_dir: Path) -> list[str]:
    """
    Recursively resolve dependencies starting from entry file.
    Returns a topologically sorted list of file paths (relative to src_dir),
    with dependencies before their dependents.
    """
    ordered: list[str] = []
    visited: set[str] = set()

    def _resolve(file_rel: str) -> None:
        file_rel = str(Path(file_rel))
        if file_rel in visited:
            return
        visited.add(file_rel)

        filepath = src_dir / file_rel
        if not filepath.is_file():
            print(f"  WARNING: File not found: {filepath}", file=sys.stderr)
            return

        deps = get_local_imports(filepath, src_dir)
        for dep in deps:
            _resolve(dep)

        ordered.append(file_rel)

    _resolve(entry)
    return ordered


def is_local_import_line(line: str, local_modules: set[str]) -> bool:
    """
    Determine if a source line is an import of a local module that should be stripped.
    Uses simple text matching on the line to avoid re-parsing.
    """
    stripped = line.strip()

    if not stripped.startswith(("import ", "from ")):
        return False

    for mod in local_modules:
        if stripped.startswith(f"from {mod} import") or stripped.startswith(f"from {mod}."):
            return True
        if stripped.startswith(f"import {mod}") and (
            stripped == f"import {mod}"
            or stripped.startswith(f"import {mod}.")
            or stripped.startswith(f"import {mod},")
            or stripped.startswith(f"import {mod} ")
        ):
            return True
        if stripped.startswith(f"from .{mod}") or stripped.startswith(f"from ..{mod}"):
            return True

    if stripped.startswith("from ."):
        return True

    return False


def build_local_module_names(ordered_files: list[str]) -> set[str]:
    """
    Build a set of module names (dotted notation) from the ordered file list.
    e.g., 'game/map.py' -> {'game.map', 'game'}
          'utils.py' -> {'utils'}
    """
    modules: set[str] = set()
    for f in ordered_files:
        p = Path(f)
        # file path -> dotted module name (game/map.py -> game.map)
        parts = list(p.parts)
        if parts[-1] == "__init__.py":
            mod_name = ".".join(parts[:-1])
        else:
            mod_name = ".".join(parts[:-1] + [p.stem])

        if mod_name:
            modules.add(mod_name)
            parts_list = mod_name.split(".")
            for i in range(1, len(parts_list)):
                modules.add(".".join(parts_list[:i]))

    return modules


def is_external_import_line(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith(("import ", "from ")) and not stripped.startswith("from .")


def strip_and_collect(filepath: Path, local_modules: set[str]) -> tuple[list[str], str]:
    """
    Read a Python file, strip all import lines, and return:
    - A list of external (stdlib/third-party) import lines to hoist
    - The remaining code content with all imports removed
    """
    lines = filepath.read_text(encoding="utf-8").splitlines()
    external_imports: list[str] = []
    code_lines: list[str] = []

    i = 0
    while i < len(lines):
        line = lines[i]

        if is_local_import_line(line, local_modules):
            while line.rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                line = lines[i]
            if "(" in line and ")" not in line:
                while i + 1 < len(lines):
                    i += 1
                    if ")" in lines[i]:
                        break
            i += 1
            continue

        if is_external_import_line(line):
            collected = [line]
            if line.rstrip().endswith("\\"):
                while line.rstrip().endswith("\\") and i + 1 < len(lines):
                    i += 1
                    line = lines[i]
                    collected.append(line)
            elif "(" in line and ")" not in line:
                while i + 1 < len(lines):
                    i += 1
                    collected.append(lines[i])
                    if ")" in lines[i]:
                        break
            external_imports.append("\n".join(collected))
            i += 1
            continue

        code_lines.append(line)
        i += 1

    return external_imports, "\n".join(code_lines)


def collapse_blank_lines(content: str) -> str:
    """Collapse multiple consecutive blank lines into a single one."""
    result_lines: list[str] = []
    prev_blank = False
    for line in content.splitlines():
        is_blank = line.strip() == ""
        if is_blank and prev_blank:
            continue
        result_lines.append(line)
        prev_blank = is_blank
    return "\n".join(result_lines)


def main() -> None:
    args = parse_args()

    script_dir = Path(__file__).resolve().parent
    src_dir = (script_dir / args.src).resolve()
    out_file = (script_dir / args.out).resolve()

    if out_file.resolve() == Path(__file__).resolve():
        print("ERROR: Output file would overwrite this script. Use a different --out path.", file=sys.stderr)
        sys.exit(1)

    if not src_dir.is_dir():
        print(f"ERROR: Source directory not found: {src_dir}", file=sys.stderr)
        sys.exit(1)

    entry_file = src_dir / args.entry
    if not entry_file.is_file():
        print(f"ERROR: Entry file not found: {entry_file}", file=sys.stderr)
        sys.exit(1)

    ordered_files = resolve_deps(args.entry, src_dir)

    local_modules = build_local_module_names(ordered_files)

    all_imports: list[str] = []
    code_parts: list[str] = []
    seen_imports: set[str] = set()

    for file_rel in ordered_files:
        filepath = src_dir / file_rel
        imports, code = strip_and_collect(filepath, local_modules)
        for imp in imports:
            normalized = imp.strip()
            if normalized not in seen_imports:
                seen_imports.add(normalized)
                all_imports.append(imp)
        code = code.strip()
        if code:
            code_parts.append(code)

    sections: list[str] = []
    if all_imports:
        sections.append("\n".join(all_imports))
    sections.extend(code_parts)

    bundle_content = "\n\n".join(sections) + "\n"
    bundle_content = collapse_blank_lines(bundle_content)

    out_file.write_text(bundle_content, encoding="utf-8")

    line_count = len(bundle_content.splitlines())
    print(f"Bundled {len(ordered_files)} files -> {out_file.name} ({line_count} lines)")
    print(f"  Order: {' -> '.join(ordered_files)}")


if __name__ == "__main__":
    main()
