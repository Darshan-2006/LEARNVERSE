"""Restricted, isolated Python learning sandbox for coding lessons and practice exercises."""

from __future__ import annotations

import ast
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from app.schemas.dynamic_learning import PythonSandboxResponse

_BLOCKED_MODULES = frozenset(
    {
        "os",
        "sys",
        "subprocess",
        "socket",
        "pathlib",
        "shutil",
        "ctypes",
        "importlib",
        "builtins",
        "multiprocessing",
        "threading",
        "http",
        "urllib",
        "requests",
        "httpx",
        "pickle",
        "marshal",
        "tempfile",
        "glob",
        "signal",
        "pty",
        "resource",
        "inspect",
        "gc",
        "code",
        "codeop",
    }
)

_BLOCKED_CALLS = frozenset(
    {
        "open",
        "eval",
        "exec",
        "compile",
        "__import__",
        "breakpoint",
        "input",
        "globals",
        "locals",
        "vars",
        "dir",
        "getattr",
        "setattr",
        "delattr",
    }
)

_BLOCKED_ATTRS = frozenset(
    {
        "__subclasses__",
        "__globals__",
        "__builtins__",
        "__import__",
        "__code__",
        "__closure__",
        "__class__",
        "__mro__",
        "__bases__",
        "__dict__",
    }
)


def validate_python_sandbox_ast(code: str) -> str | None:
    """Return a rejection reason if code uses unsafe constructs, else None."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError on line {exc.lineno}: {exc.msg}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in _BLOCKED_MODULES:
                    return f"Import of restricted module '{root_mod}' is blocked in the sandbox."
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod in _BLOCKED_MODULES:
                return f"Import from restricted module '{root_mod}' is blocked in the sandbox."
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in _BLOCKED_CALLS:
                return f"Call to restricted builtin '{node.func.id}()' is blocked in the sandbox."
        elif isinstance(node, ast.Attribute):
            if node.attr in _BLOCKED_ATTRS:
                return f"Access to internal attribute '{node.attr}' is blocked in the sandbox."
    return None


def execute_python_sandbox(
    code: str, stdin: str = "", timeout_seconds: float = 4.0
) -> PythonSandboxResponse:
    """Execute validated educational Python code inside an isolated subprocess."""
    reason = validate_python_sandbox_ast(code)
    if reason is not None:
        is_syntax = reason.startswith("SyntaxError")
        return PythonSandboxResponse(
            executed=False,
            exit_code=1 if is_syntax else None,
            stdout="",
            stderr=reason if is_syntax else "",
            blocked_reason=None if is_syntax else reason,
            timed_out=False,
            execution_ms=0,
        )

    started = time.perf_counter()
    with tempfile.NamedTemporaryFile("w", suffix=".py", encoding="utf-8", delete=False) as tmp:
        tmp.write(code)
        tmp_path = Path(tmp.name)

    try:
        completed = subprocess.run(
            [sys.executable, "-I", str(tmp_path)],
            input=stdin,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            shell=False,
        )
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return PythonSandboxResponse(
            executed=True,
            exit_code=completed.returncode,
            stdout=completed.stdout[:8192],
            stderr=completed.stderr[:8192],
            blocked_reason=None,
            timed_out=False,
            execution_ms=elapsed_ms,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        stdout_text = exc.stdout if isinstance(exc.stdout, str) else ""
        return PythonSandboxResponse(
            executed=True,
            exit_code=None,
            stdout=stdout_text[:4096],
            stderr=f"Execution timed out after {timeout_seconds:.1f}s.",
            blocked_reason=None,
            timed_out=True,
            execution_ms=elapsed_ms,
        )
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
