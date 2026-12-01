#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run Middle Chinese -> Dialect profiling for registered Hakka varieties.

Invokes `sinitic-lexicon-skills/skills/dialect-tshet-uinh-deriver/scripts/profile_mc_rules.py`
across dialects in `dialects.json` against `Hakka-Char-Tables/data/`.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_registry() -> dict:
    return json.loads((REPO_ROOT / "dialects.json").read_text(encoding="utf-8"))


def resolve_dir(cli_val: Path | None, env_name: str, default_rel: str, label: str) -> Path:
    raw = cli_val or (Path(os.environ[env_name]) if env_name in os.environ else (REPO_ROOT / default_rel))
    path = raw.resolve()
    if not path.exists():
        print(f"[error] Missing {label} directory: {path}", file=sys.stderr)
        print(f"        Pass CLI flag or set {env_name}.", file=sys.stderr)
        sys.exit(1)
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dialect", nargs="*", help="Filter by dialect slug(s) (default: all registered dialects)")
    ap.add_argument("--char-tables-dir", type=Path, default=None, help="Path to Hakka-Char-Tables/data")
    ap.add_argument("--skills-dir", type=Path, default=None, help="Path to sinitic-lexicon-skills repo")
    args = ap.parse_args()

    reg = load_registry()
    tables_dir = resolve_dir(
        args.char_tables_dir,
        "HAKKA_CHAR_TABLES_DIR",
        reg.get("charTablesDefaultDir", "../Hakka-Char-Tables/data"),
        "Hakka-Char-Tables data",
    )
    skills_dir = resolve_dir(
        args.skills_dir,
        "SINITIC_LEXICON_SKILLS_DIR",
        reg.get("skillsDefaultDir", "../sinitic-lexicon-skills"),
        "sinitic-lexicon-skills",
    )
    profiler = skills_dir / "skills" / "dialect-tshet-uinh-deriver" / "scripts" / "profile_mc_rules.py"
    if not profiler.exists():
        print(f"[error] Profiler script not found: {profiler}", file=sys.stderr)
        sys.exit(1)

    selected = set(args.dialect) if args.dialect else None
    targets = [d for d in reg["dialects"] if not selected or d["slug"] in selected]
    if not targets:
        print(f"[error] No matching dialects for {args.dialect}", file=sys.stderr)
        sys.exit(2)

    profiles_dir = REPO_ROOT / "profiles"
    profiles_dir.mkdir(parents=True, exist_ok=True)

    for d in targets:
        tsv_path = tables_dir / d["charTable"]
        if not tsv_path.exists():
            print(f"[error] Missing char table for {d['slug']}: {tsv_path}", file=sys.stderr)
            sys.exit(1)
        out_path = profiles_dir / f"{d['slug']}.md"
        cmd = [
            sys.executable,
            str(profiler),
            "--input",
            str(tsv_path),
            "--preset",
            d.get("preset", "hakka_taiwan"),
            "--out",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
