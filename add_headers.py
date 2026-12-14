"""add_headers.py - one-time tool that adds a standard header to project files."""
import re
import sys
import textwrap
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_URL = "https://github.com/normc812/sdev220_inventory_web/blob/main/"
AUTHOR = "N Blizard with AI assistance"
TODAY = date.today().strftime("%m/%d/%y")
EXTS = {".py", ".html", ".css", ".js"}
SKIP_DIRS = {".venv", "venv", ".git", "__pycache__", "staticfiles", "migrations", "node_modules"}
SKIP_FILES = {"add_headers.py"}
MARKER = "Author:"

# Purpose of each file, 1-2 lines. Key = path from the folder with manage.py.
PURPOSES = {
    "inventory/models.py": "Defines the database tables for items, client jobs and history.",
    "inventory/forms.py": "Web forms for items, stock actions, jobs and restore, with their validation.",
    "inventory/templates/inventory/base.html": "Shared page layout: logo, navigation bar and message area.",
    "inventory/templates/inventory/history.html": "History page listing every transaction, newest first, with filters.",
    "inventory/templates/inventory/item_list.html": "Inventory page with summary counts, filters and the item table.",
    "inventory/templates/registration/login.html": "Login page with the splash screen and show/hide password toggle.",
    "inventory/static/inventory/style.css": "Site-wide styling for layout, tables, forms, buttons and the splash screen.",
    # add the rest here
}


def purpose_for(rel):
    return PURPOSES.get(rel, "TODO: describe the purpose of this file.")


def lines_block(name, rel, width=64):
    wrapped = textwrap.wrap(purpose_for(rel), width=width)[:2]
    rows = [("File:", name), ("Author:", AUTHOR), ("Purpose:", wrapped[0])]
    if len(wrapped) > 1:
        rows.append(("", wrapped[1]))
    rows += [("Date:", TODAY), ("GitHub:", REPO_URL + rel)]
    return [f"{k:<9} {v}".rstrip() for k, v in rows]


def build(ext, name, rel):
    body = lines_block(name, rel)
    bar = "=" * 70
    if ext == ".py":
        return [f"# {bar}"] + [f"# {b}" for b in body] + [f"# {bar}"]
    if ext == ".js":
        return [f"// {bar}"] + [f"// {b}" for b in body] + [f"// {bar}"]
    if ext == ".css":
        return ["/* " + bar] + [f"   {b}" for b in body] + ["   " + bar + " */"]
    return ["{% comment %}", bar] + body + [bar, "{% endcomment %}"]  # .html


def insert_point(ext, lines):
    i = 0
    if ext == ".py":
        while i < len(lines) and re.match(r"#!|#.*coding[:=]", lines[i]):
            i += 1
    elif ext == ".html":      # {% extends %} must stay the first tag
        while i < len(lines) and re.match(r"\s*{%\s*(extends|load)\b", lines[i]):
            i += 1
    return i


def main(apply):
    changed = todo = 0
    for path in sorted(ROOT.rglob("*")):
        if (path.suffix not in EXTS or path.name in SKIP_FILES
                or SKIP_DIRS & set(path.relative_to(ROOT).parts)):
            continue
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        if MARKER in "\n".join(text.splitlines()[:20]):
            continue                                   # already has a header
        lines = text.splitlines()
        i = insert_point(path.suffix, lines)
        lines[i:i] = build(path.suffix, path.name, rel) + [""]
        if rel not in PURPOSES:
            todo += 1
        print(("UPDATE " if apply else "would update ") + rel)
        if apply:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        changed += 1
    print(f"\n{changed} file(s); {todo} still need a purpose line.")


if __name__ == "__main__":
    main("--apply" in sys.argv)