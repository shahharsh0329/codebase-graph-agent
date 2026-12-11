"""Turn a folder of Python files into functions and the calls between them."""
import ast
from pathlib import Path

SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist"}


def module_name(root: Path, path: Path) -> str:
    parts = list(path.relative_to(root).with_suffix("").parts)
    if parts and parts[0] == "src":
        parts = parts[1:]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def import_map(tree: ast.Module, module: str, is_package: bool) -> dict[str, str]:
    """Local name -> full dotted name, for every import in the file."""
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.asname:
                    names[a.asname] = a.name
                else:
                    first = a.name.split(".")[0]
                    names[first] = first
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:  # relative import such as `from .utils import x`
                parts = module.split(".")
                drop = node.level - 1 if is_package else node.level
                parts = parts[: len(parts) - drop]
                base = ".".join(parts + ([base] if base else []))
            for a in node.names:
                names[a.asname or a.name] = f"{base}.{a.name}" if base else a.name
    return names


def dotted(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        left = dotted(node.value)
        return f"{left}.{node.attr}" if left else None
    return None


def parse_repo(root: str) -> tuple[list[dict], list[tuple[str, str]]]:
    root_path = Path(root).resolve()
    functions: dict[str, dict] = {}
    pending = []  # (function id, ast node, module, class name, imports)

    for path in sorted(root_path.rglob("*.py")):
        if SKIP & set(path.relative_to(root_path).parts):
            continue
        source = path.read_text(encoding="utf-8", errors="ignore")
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        module = module_name(root_path, path)
        imports = import_map(tree, module, path.name == "__init__.py")

        def visit(body, prefix, cls):
            for node in body:
                if isinstance(node, ast.ClassDef):
                    visit(node.body, f"{prefix}.{node.name}", f"{prefix}.{node.name}")
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fid = f"{prefix}.{node.name}".lstrip(".")
                    functions[fid] = {
                        "id": fid,
                        "name": node.name,
                        "file": path.relative_to(root_path).as_posix(),
                        "line": node.lineno,
                        "source": ast.get_source_segment(source, node) or "",
                    }
                    pending.append((fid, node, module, cls, imports))

        visit(tree.body, module, None)

    calls = set()
    for fid, node, module, cls, imports in pending:
        for call in (n for n in ast.walk(node) if isinstance(n, ast.Call)):
            name = dotted(call.func)
            # Handle `ClassName(...).method()`
            if not name and isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Call):
                owner = dotted(call.func.value.func)
                name = f"{owner}.{call.func.attr}" if owner else None
            if not name:
                continue
            first, _, rest = name.partition(".")
            if first in ("self", "cls") and cls:
                target = f"{cls}.{rest}".lstrip(".")
            elif first in imports:
                target = f"{imports[first]}.{rest}" if rest else imports[first]
            else:
                target = f"{module}.{name}".lstrip(".")
            if target not in functions and f"{target}.__init__" in functions:
                target = f"{target}.__init__"
            if target in functions and target != fid:
                calls.add((fid, target))
    return list(functions.values()), sorted(calls)
