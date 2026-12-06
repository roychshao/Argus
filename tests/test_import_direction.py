"""v0.0.4 T1 — import-direction lint (design spec §1 依賴方向鐵律).

The rule: NO module under argus/backend/ may import argus.runtimes.* or
argus.adapters.* directly. ``runtimes_registry.py`` is the single crossing
point; core pipeline modules ask the registry (lookup / tool_map_for /
fingerprints / the bridge accessors), and per-runtime bridge modules
(normalizers/<runtime>.py) reach runtime/adapter internals only through
those accessors — so a grep for the forbidden packages in the backend tree
hits exactly one file. Third-party integrations live OUTSIDE argus/ and
import ONLY argus.backend.runtimes_registry — the direction the lint
protects.

AST-based like the v0.0.3.2 lock-discipline tests (tests/test_backend_
storage.py): relative imports are resolved against each file's package, so
the pre-T1 ``from ...runtimes.hermes import ...`` spelling is caught, not
just the absolute form; ``from .. import runtimes`` (attribute form, no
module string) is caught via the alias names; and an importlib literal is
caught too (laundering). The positive control pins the scan's honesty:
the registry's own crossings must be visible to the very same checker.
"""
import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND = REPO_ROOT / "argus" / "backend"
EXEMPT = {"runtimes_registry.py"}          # THE single crossing point
FORBIDDEN = ("argus.runtimes", "argus.adapters")


def _module_of(py: Path) -> tuple[str, bool]:
    """(dotted module name WITHOUT the __init__ suffix, is_package)."""
    names = [p[:-3] if p.endswith(".py") else p
             for p in py.relative_to(REPO_ROOT).parts]
    if names[-1] == "__init__":
        return ".".join(names[:-1]), True
    return ".".join(names), False


def _resolved_names(node, module_name: str, is_pkg: bool) -> list[str]:
    """Every dotted name this import statement can reach, at absolute form."""
    if isinstance(node, ast.Import):
        return [a.name for a in node.names]
    if node.level == 0:
        return [node.module] if node.module else [a.name for a in node.names]
    parts = module_name.split(".")
    if not is_pkg:
        parts = parts[:-1]                 # plain module: its package is above
    climb = node.level - 1
    if climb > len(parts):
        return ["<beyond-root>"]
    base = parts[:len(parts) - climb] if climb else parts
    root = ".".join(base)
    if node.module:
        return [f"{root}.{node.module}"]
    # `from .. import X` — X may be a subpackage: check each alias
    return [root] + [f"{root}.{a.name}" for a in node.names]


def _is_forbidden(name: str) -> bool:
    return any(name == f or name.startswith(f + ".") for f in FORBIDDEN)


def _is_dynamic_import(node: ast.Call) -> bool:
    f = node.func
    if isinstance(f, ast.Attribute) and f.attr in ("import_module", "__import__"):
        return True
    return isinstance(f, ast.Name) and f.id == "__import__"


def _scan_source(source: str, module_name: str, is_pkg: bool) -> list[tuple]:
    hits = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for name in _resolved_names(node, module_name, is_pkg):
                if _is_forbidden(name):
                    hits.append((node.lineno, name))
        elif isinstance(node, ast.Call) and _is_dynamic_import(node) \
                and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                    and _is_forbidden(arg.value):
                hits.append((node.lineno, f"[dynamic] {arg.value}"))
    return hits


def _scan_file(py: Path) -> list[tuple]:
    name, is_pkg = _module_of(py)
    return _scan_source(py.read_text(encoding="utf-8"), name, is_pkg)


# --------------------------------------------------------------- the lint

def test_backend_modules_never_cross_into_runtime_or_adapter_packages():
    files = sorted(BACKEND.rglob("*.py"))
    assert files, f"scan found no files under {BACKEND} — checker broken"
    offenders = {str(py.relative_to(BACKEND)): hits
                 for py in files
                 if py.name not in EXEMPT and (hits := _scan_file(py))}
    assert not offenders, (
        "import-direction violation (design §1): only runtimes_registry.py "
        f"may import argus.runtimes/argus.adapters — {offenders}")


def test_positive_control_the_registry_itself_crosses():
    """The lint is not vacuously green: the exempt file must show BOTH
    crossings through the exact same scanner (if the scanner grammar ever
    breaks, this fails loudly instead of blessing the tree)."""
    hits = _scan_file(BACKEND / "runtimes_registry.py")
    targets = {name for _, name in hits}
    assert any(t.startswith("argus.runtimes") for t in targets), targets
    assert any(t.startswith("argus.adapters") for t in targets), targets


# --------------------------------------------------- grammar self-tests

def test_relative_form_is_caught():
    # the exact pre-T1 hermes-normalizer spelling (3 dots, file at
    # argus/backend/normalizers/hermes.py):
    hits = _scan_source("from ...runtimes.hermes import _iso\n",
                        "argus.backend.normalizers.hermes", False)
    assert hits == [(1, "argus.runtimes.hermes")]


def test_attribute_relative_form_is_caught():
    # the pre-T1 importer spelling (attribute form, no module string):
    hits = _scan_source("from ..runtimes import hermes as rh\n",
                        "argus.backend.importer", False)
    assert hits == [(1, "argus.runtimes")]
    # `from .. import adapters` — subpackage via alias name
    hits = _scan_source("from .. import adapters\n",
                        "argus.backend.something", False)
    assert (1, "argus.adapters") in hits


def test_absolute_and_dynamic_forms_are_caught():
    assert _scan_source("import argus.runtimes.hermes\n",
                        "argus.backend.x", False) == [(1, "argus.runtimes.hermes")]
    assert _scan_source("from argus.adapters import superpowers\n",
                        "argus.backend.x", False) == [(1, "argus.adapters")]
    assert _scan_source(
        "import importlib\nimportlib.import_module('argus.runtimes.hermes')\n",
        "argus.backend.x", False) == [(2, "[dynamic] argus.runtimes.hermes")]


def test_registry_own_import_is_not_flagged():
    # what the bridge DOES look like: importing the registry itself is legal
    assert _scan_source("from .. import runtimes_registry as _registry\n",
                        "argus.backend.normalizers.hermes", False) == []


# ------------------------------------------- v0.0.10 M1: profiles leaf law
# contracts/semantic-pipeline.md §19 (import-direction law): argus/profiles/
# is a PURE-DATA LEAF — it may never import argus.backend.*, argus.runtimes.*
# or argus.adapters.* (any direction across those edges except the ONE
# legal edge registry->profiles inverts the dependency the profile seam is
# built on). Same AST scanner as the backend lint, mirrored predicate.

PROFILES_DIR = REPO_ROOT / "argus" / "profiles"
FORBIDDEN_FROM_PROFILES = ("argus.backend", "argus.runtimes", "argus.adapters")


def _is_forbidden_from_profiles(name: str) -> bool:
    return any(name == f or name.startswith(f + ".")
               for f in FORBIDDEN_FROM_PROFILES)


def _scan_profiles_source(source: str, module_name: str,
                          is_pkg: bool) -> list[tuple]:
    hits = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for nm in _resolved_names(node, module_name, is_pkg):
                if _is_forbidden_from_profiles(nm):
                    hits.append((node.lineno, nm))
        elif isinstance(node, ast.Call) and _is_dynamic_import(node) \
                and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Constant) \
                    and isinstance(arg.value, str) \
                    and _is_forbidden_from_profiles(arg.value):
                hits.append((node.lineno, f"[dynamic] {arg.value}"))
    return hits


def test_profiles_package_never_imports_backend_or_runtime_or_adapter():
    files = sorted(PROFILES_DIR.rglob("*.py"))
    assert files, f"scan found no files under {PROFILES_DIR} — checker broken"
    offenders = {}
    for py in files:
        name, is_pkg = _module_of(py)
        if (hits := _scan_profiles_source(
                py.read_text(encoding="utf-8"), name, is_pkg)):
            offenders[str(py.relative_to(PROFILES_DIR))] = hits
    assert not offenders, (
        "profiles-leaf direction violation (§19): argus/profiles/ must be "
        f"stdlib-only — {offenders}")


def test_profiles_lint_positive_control():
    """The mirrored scanner is not vacuously green: the exact forbidden
    spellings are caught, and the ONE legal crossing (backend -> profiles,
    the registry's own import) is NOT flagged by the backend-side lint."""
    assert _scan_profiles_source("from argus.backend import storage\n",
                                 "argus.profiles.x", False) == [
        (1, "argus.backend")]
    assert _scan_profiles_source("from .. import backend\n",
                                 "argus.profiles", True) == [
        (1, "argus.backend")]
    assert _scan_profiles_source("import re\nfrom dataclasses import dataclass\n",
                                 "argus.profiles", True) == []
    # the legal direction, through the ORIGINAL scanner: registry's import
    # of the profiles package must not trip the backend lint
    assert _scan_source("from .. import profiles as _profiles_pkg\n",
                        "argus.backend.runtimes_registry", False) == []
