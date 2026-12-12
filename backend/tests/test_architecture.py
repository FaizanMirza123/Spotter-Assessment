from __future__ import annotations

import ast
import sys
from collections.abc import Callable
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
WALL_CLOCK_CALLS = ("datetime.now(", "datetime.utcnow(", "timezone.now(", "time.time(")


def _python_files(package: str) -> list[Path]:
    return sorted((BACKEND_DIR / package).rglob("*.py"))


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module)
    return modules


def _is_within(module: str, package: str) -> bool:
    return module == package or module.startswith(f"{package}.")


def _import_violations(package: str, is_forbidden: Callable[[Path, str], bool]) -> list[str]:
    return [
        f"{path.relative_to(BACKEND_DIR)} imports {module}"
        for path in _python_files(package)
        for module in sorted(_imported_modules(path))
        if is_forbidden(path, module)
    ]


def test_domain_imports_only_stdlib_and_domain() -> None:
    def is_forbidden(path: Path, module: str) -> bool:
        top_level = module.split(".")[0]
        if top_level in sys.stdlib_module_names or top_level in {"__future__", "domain"}:
            return False
        return not (top_level == "shapely" and path.name == "simplify.py")

    assert _import_violations("domain", is_forbidden) == []


def test_integrations_do_not_import_services_or_api() -> None:
    def is_forbidden(_: Path, module: str) -> bool:
        return _is_within(module, "services") or _is_within(module, "api")

    assert _import_violations("integrations", is_forbidden) == []


def test_services_do_not_import_api_drf_or_django_http() -> None:
    def is_forbidden(_: Path, module: str) -> bool:
        return any(
            _is_within(module, package) for package in ("api", "rest_framework", "django.http")
        )

    assert _import_violations("services", is_forbidden) == []


def test_no_wall_clock_below_api() -> None:
    violations = [
        f"{path.relative_to(BACKEND_DIR)} calls {call}"
        for package in ("domain", "integrations", "services")
        for path in _python_files(package)
        for call in WALL_CLOCK_CALLS
        if call in path.read_text(encoding="utf-8")
    ]

    assert violations == []
