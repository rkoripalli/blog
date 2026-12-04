"""Static QA checks that need no app and no network (HOM-1402).

Run from the repo root: python scripts/qa_static_checks.py [BASE_SHA]
Exit 1 and one line per problem when a check fails. Checks:
  eol     tracked text files must not hold CRLF in the index
  diff    `git diff --check BASE...HEAD` (trailing space, conflict markers)
  js      node --check on tracked .js files and on inline <script> blocks of .html (HTML comments skipped)
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

problems: list[str] = []


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def check_eol() -> None:
    for line in git("ls-files", "--eol").splitlines():
        info, _, path = line.partition("\t")
        # Files marked -text in .gitattributes (vendored, sha256-pinned) keep their bytes.
        if "attr/-text" in info:
            continue
        if info.split()[0] in ("i/crlf", "i/mixed"):
            problems.append(
                f"eol: {path} has {info.split()[0][2:].upper()} line endings in the index (use LF)"
            )


def check_diff(base: str) -> None:
    r = subprocess.run(
        ["git", "diff", "--check", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode:
        problems.extend(f"diff: {ln}" for ln in r.stdout.splitlines()[:30])


def node_check(label: str, src: str, suffix: str = ".js") -> None:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / f"x{suffix}"
        f.write_text(src, encoding="utf-8")
        r = subprocess.run(
            ["node", "--check", str(f)], capture_output=True, text=True, check=False
        )
    if r.returncode:
        err = next(
            (ln for ln in r.stderr.splitlines() if "Error" in ln),
            r.stderr.strip()[:200],
        )
        problems.append(f"js: {label}: {err}")


def check_js() -> None:
    inline = re.compile(
        r"<script(?P<attrs>[^>]*)>(?P<body>.*?)</script>", re.DOTALL | re.IGNORECASE
    )
    for path in git("ls-files", "*.js", "*.html").split():
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        if path.endswith(".html"):
            text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
        if path.endswith(".js"):
            node_check(path, text)
            continue
        for i, m in enumerate(inline.finditer(text), 1):
            attrs, body = m["attrs"], m["body"]
            if (
                "src=" in attrs
                or not body.strip()
                or re.search(r"type=.(?!module|text/javascript)", attrs)
            ):
                continue
            node_check(
                f"{path} inline script #{i}",
                body,
                ".mjs" if "module" in attrs else ".js",
            )


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else ""
    check_eol()
    if base:
        check_diff(base)
    check_js()
    print("\n".join(problems) if problems else "qa_static_checks: ok")
    sys.exit(1 if problems else 0)
