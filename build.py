#!/usr/bin/env python3
"""
build.py — compile main.tex into main.pdf and clean up auxiliary files.

Usage:
    python3 build.py
    python3 build.py --keep-log      # keep the .log file
    python3 build.py --main other    # compile other.tex instead of main.tex

Requires a working TeX installation (pdflatex, bibtex) on PATH.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# Extensions LaTeX/BibTeX generate that we don't want lying around afterward.
AUX_EXTENSIONS = [
    ".aux", ".log", ".out", ".toc", ".lof", ".lot",
    ".bbl", ".blg", ".fls", ".fdb_latexmk", ".synctex.gz",
    ".nav", ".snm", ".vrb", ".xdv",
]


def run(cmd, cwd):
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
    print(result.stdout[-4000:])  # tail of the log, full logs are huge
    return result.returncode


def compile_paper(root: Path, main: str) -> bool:
    tex_file = f"{main}.tex"
    if not (root / tex_file).exists():
        print(f"Error: {tex_file} not found in {root}")
        return False

    # pdflatex -> bibtex -> pdflatex -> pdflatex to resolve references/citations.
    steps = [
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_file],
        ["bibtex", main],
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_file],
        ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_file],
    ]

    for step in steps:
        code = run(step, cwd=root)
        # bibtex returns nonzero if there's nothing to cite yet on a first
        # run; only pdflatex failures should stop the build.
        if code != 0 and step[0] == "pdflatex":
            print(f"Build failed at step: {' '.join(step)}")
            return False

    pdf_path = root / f"{main}.pdf"
    return pdf_path.exists()


def clean_aux(root: Path, main: str, keep_log: bool):
    for ext in AUX_EXTENSIONS:
        if keep_log and ext == ".log":
            continue
        f = root / f"{main}{ext}"
        if f.exists():
            f.unlink()
            print(f"Removed {f.name}")

    # LaTeX build directories some editors create
    for d in ("auto", "_minted"):
        dpath = root / d
        if dpath.exists():
            shutil.rmtree(dpath)
            print(f"Removed {d}/")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", default="main",
                         help="Base name of the .tex file to compile (default: main)")
    parser.add_argument("--keep-log", action="store_true",
                         help="Keep the .log file after building")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent

    ok = compile_paper(root, args.main)
    clean_aux(root, args.main, args.keep_log)

    if ok:
        print(f"\nSuccess: {args.main}.pdf is ready in {root}")
        sys.exit(0)
    else:
        print("\nBuild did not produce a PDF. Check the output above for the LaTeX error.")
        sys.exit(1)


if __name__ == "__main__":
    main()
