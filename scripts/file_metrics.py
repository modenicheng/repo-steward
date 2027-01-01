#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import ignored_by_config, load_config, tracked_files

SOURCE_SUFFIXES = {
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".rs", ".go", ".py",
    ".js", ".jsx", ".ts", ".tsx", ".vue", ".java", ".kt", ".kts", ".cs",
    ".rb", ".php", ".swift", ".scala", ".zig", ".lua", ".sh", ".bash",
}

UNIT_MANIFESTS = {
    "Cargo.toml", "package.json", "pyproject.toml", "go.mod",
    "pom.xml", "build.gradle", "build.gradle.kts", "Package.swift",
}


def count_lines(path: Path) -> tuple[int, int] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    lines = text.splitlines()
    return len(lines), sum(1 for line in lines if line.strip())


def nearest_crate_root(rel: str, crate_roots: set[str]) -> str | None:
    parent = Path(rel).parent
    while parent.as_posix() not in (".", ""):
        key = parent.as_posix()
        if key in crate_roots:
            return key
        parent = parent.parent
    return None


def scan(
    root: Path,
    warn_lines: int | None = None,
    high_lines: int | None = None,
    module_warn_lines: int | None = None,
    module_high_lines: int | None = None,
    module_warn_files: int | None = None,
    module_high_files: int | None = None,
) -> dict:
    config = load_config(root)
    cfg = config.get("scan", {})
    warn = int(warn_lines if warn_lines is not None else cfg.get("warn_lines", 600))
    high = int(high_lines if high_lines is not None else cfg.get("high_lines", 1000))
    mod_warn = int(module_warn_lines if module_warn_lines is not None else cfg.get("module_warn_lines", 3000))
    mod_high = int(module_high_lines if module_high_lines is not None else cfg.get("module_high_lines", 6000))
    mod_warn_files = int(module_warn_files if module_warn_files is not None else cfg.get("module_warn_files", 15))
    mod_high_files = int(module_high_files if module_high_files is not None else cfg.get("module_high_files", 30))

    tracked = [rel for rel in tracked_files(root) if not ignored_by_config(rel, config)]
    crate_roots = {
        Path(rel).parent.as_posix()
        for rel in tracked
        if Path(rel).name in UNIT_MANIFESTS and Path(rel).parent.as_posix() != "."
    }

    findings = []
    crate_stats: dict[str, dict[str, int]] = {}
    module_stats: dict[str, dict[str, int]] = {}

    for rel in tracked:
        if (root / rel).suffix.lower() not in SOURCE_SUFFIXES:
            continue
        counts = count_lines(root / rel)
        if counts is None:
            continue
        total, nonblank = counts
        if nonblank >= warn:
            findings.append({
                "severity": "high" if nonblank >= high else "review",
                "path": rel,
                "lines": total,
                "nonblank_lines": nonblank,
            })

        crate = nearest_crate_root(rel, crate_roots)
        if crate:
            entry = crate_stats.setdefault(crate, {"files": 0, "lines": 0, "nonblank_lines": 0})
            entry["files"] += 1
            entry["lines"] += total
            entry["nonblank_lines"] += nonblank

        parent = Path(rel).parent.as_posix()
        if parent != "." and parent != crate:
            entry = module_stats.setdefault(parent, {"files": 0, "lines": 0, "nonblank_lines": 0})
            entry["files"] += 1
            entry["lines"] += total
            entry["nonblank_lines"] += nonblank

    module_findings = []
    for kind, stats in (("crate", crate_stats), ("module", module_stats)):
        for unit_path, data in stats.items():
            if data["nonblank_lines"] >= mod_warn or data["files"] >= mod_warn_files:
                is_high = data["nonblank_lines"] >= mod_high or data["files"] >= mod_high_files
                module_findings.append({
                    "severity": "high" if is_high else "review",
                    "kind": kind,
                    "path": unit_path,
                    "files": data["files"],
                    "lines": data["lines"],
                    "nonblank_lines": data["nonblank_lines"],
                })

    findings.sort(key=lambda x: x["nonblank_lines"], reverse=True)
    module_findings.sort(key=lambda x: (x["nonblank_lines"], x["files"]), reverse=True)
    return {
        "warn_lines": warn,
        "high_lines": high,
        "module_warn_lines": mod_warn,
        "module_high_lines": mod_high,
        "module_warn_files": mod_warn_files,
        "module_high_files": mod_high_files,
        "findings": findings,
        "module_findings": module_findings,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--warn-lines", type=int)
    ap.add_argument("--high-lines", type=int)
    ap.add_argument("--module-warn-lines", type=int)
    ap.add_argument("--module-high-lines", type=int)
    ap.add_argument("--module-warn-files", type=int)
    ap.add_argument("--module-high-files", type=int)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    result = scan(
        Path(args.root).resolve(),
        args.warn_lines,
        args.high_lines,
        args.module_warn_lines,
        args.module_high_lines,
        args.module_warn_files,
        args.module_high_files,
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif not result["findings"] and not result["module_findings"]:
        print("file-metrics: no size signals")
    else:
        for f in result["findings"]:
            print(f"{f['severity']:>6}  {f['nonblank_lines']:>6} nonblank  {f['path']}")
        for f in result["module_findings"]:
            print(
                f"{f['severity']:>6}  {f['nonblank_lines']:>6} nonblank  "
                f"{f['files']:>3} files  [{f['kind']}] {f['path']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
