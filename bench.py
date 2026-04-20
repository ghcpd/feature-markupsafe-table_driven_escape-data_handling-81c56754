"""Comprehensive benchmark suite for MarkupSafe escape operations.

Benchmarks both the native Python and optional C speedups implementations
across various string profiles.  Supports JSON output for CI integration
and can compare numeric vs. named HTML entity styles.

Usage
-----
    python bench.py              # standard pyperf benchmarks
    python bench.py --json       # emit JSON summary to stdout
    python bench.py --named      # include named-entity benchmarks
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import typing as t

# ---------------------------------------------------------------------------
# Benchmark scenario definitions
# ---------------------------------------------------------------------------

#: Each scenario is a (label, Python expression) pair.  The expression is
#: evaluated in the benchmark harness to produce the input string ``s``.
ESCAPE_SCENARIOS: list[tuple[str, str]] = [
    ("short escape", '"<strong>Hello, World!</strong>"'),
    ("long escape", '"Hello, World!" * 1000'),
    ("short plain", '"Hello, World!"'),
    ("long plain", '"Hello, World!" * 1000'),
    ("long suffix", '"<strong>Hello, World!</strong>" + "x" * 100_000'),
]

#: Additional scenarios exercised when ``--named`` is supplied.
NAMED_ENTITY_SCENARIOS: list[tuple[str, str]] = [
    ("short quotes", "'He said \"hello\"'"),
    ("mixed entities", '"<em>rock & roll</em>"'),
]

IMPLEMENTATIONS: list[str] = ["native", "speedups"]


def _build_setup_block(mod: str, expr: str) -> str:
    """Return the ``-s`` setup code for a *pyperf timeit* invocation."""
    return (
        "import markupsafe\n"
        f"from markupsafe._{mod} import _escape_inner\n"
        "markupsafe._escape_inner = _escape_inner\n"
        "from markupsafe import escape\n"
        f"s = {expr}"
    )


def _build_named_setup_block(mod: str, expr: str) -> str:
    """Setup block that activates named-entity escaping before timing."""
    return (
        "import markupsafe\n"
        f"from markupsafe._{mod} import _escape_inner\n"
        "markupsafe._escape_inner = _escape_inner\n"
        "from markupsafe import escape, set_escape_table, _NAMED_ESCAPE_TABLE\n"
        "set_escape_table(_NAMED_ESCAPE_TABLE)\n"
        f"s = {expr}"
    )


# ---------------------------------------------------------------------------
# Benchmark runners
# ---------------------------------------------------------------------------

def run_pyperf_benchmarks(
    scenarios: list[tuple[str, str]],
    implementations: list[str] | None = None,
    *,
    setup_fn: t.Callable[[str, str], str] = _build_setup_block,
    label_prefix: str = "",
) -> None:
    """Run *pyperf timeit* for each (scenario, implementation) pair."""
    if implementations is None:
        implementations = IMPLEMENTATIONS

    for name, expr in scenarios:
        for mod in implementations:
            label = f"{label_prefix}{name} {mod}" if label_prefix else f"{name} {mod}"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pyperf",
                    "timeit",
                    "--name",
                    label,
                    "-s",
                    setup_fn(mod, expr),
                    "escape(s)",
                ]
            )


def run_quick_benchmarks(
    scenarios: list[tuple[str, str]],
    implementations: list[str] | None = None,
    *,
    warmup: int = 50,
    iterations: int = 500,
) -> list[dict[str, t.Any]]:
    """Lightweight in-process benchmarks that return structured results.

    Useful for quick comparisons and JSON output mode.
    """
    if implementations is None:
        implementations = IMPLEMENTATIONS

    results: list[dict[str, t.Any]] = []

    for name, expr in scenarios:
        for mod in implementations:
            try:
                ns: dict[str, t.Any] = {}
                exec(  # noqa: S102 – intentional benchmark setup
                    "import markupsafe\n"
                    f"from markupsafe._{mod} import _escape_inner\n"
                    "markupsafe._escape_inner = _escape_inner\n"
                    "from markupsafe import escape\n"
                    f"s = {expr}",
                    ns,
                )
            except ImportError:
                continue

            escape_fn = ns["escape"]
            s = ns["s"]

            # Warm-up
            for _ in range(warmup):
                escape_fn(s)

            # Timed iterations
            start = time.perf_counter_ns()
            for _ in range(iterations):
                escape_fn(s)
            elapsed_ns = time.perf_counter_ns() - start

            results.append(
                {
                    "scenario": name,
                    "implementation": mod,
                    "iterations": iterations,
                    "total_ns": elapsed_ns,
                    "mean_ns": elapsed_ns / iterations,
                }
            )

    return results


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:
    """Parse arguments and dispatch benchmark execution."""
    if argv is None:
        argv = sys.argv[1:]

    use_json = "--json" in argv
    include_named = "--named" in argv

    if use_json:
        results = run_quick_benchmarks(ESCAPE_SCENARIOS)
        if include_named:
            results.extend(run_quick_benchmarks(NAMED_ENTITY_SCENARIOS))
        json.dump(results, sys.stdout, indent=2)
        print()  # trailing newline
    else:
        run_pyperf_benchmarks(ESCAPE_SCENARIOS)
        if include_named:
            run_pyperf_benchmarks(
                NAMED_ENTITY_SCENARIOS,
                setup_fn=_build_named_setup_block,
                label_prefix="named: ",
            )


if __name__ == "__main__":
    main()
