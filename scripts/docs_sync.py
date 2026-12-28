"""Build the optional consolidated guide and check documentation language pairs."""
from pathlib import Path
import re

root = Path("docs")
ru = {p.name for p in (root / "ru").glob("*.md")}
en = {p.name for p in (root / "en").glob("*.md")}
for name in sorted(ru ^ en):
    missing = "en" if name in ru else "ru"
    print(f"::warning::Missing {missing} documentation counterpart: {name}")
paths = [Path("AGENTS.md")]
for lang in ("ru", "en"):
    paths.extend(sorted((root / lang).glob("*.md")))
paths.extend(sorted(root.glob("*.md")))
header = "# Monophenomenalism — Workspace / Монофеноменализм — Воркспейс\n\nConsolidated documentation / Объединённая документация\n"
output = header + "".join(
    "\n---\n\nSource / Источник: " + p.as_posix() + "\n\n" +
    p.read_text(encoding="utf-8").rstrip() + "\n" for p in paths
)
target = Path("llms-full.txt")
if not target.exists() or target.read_text(encoding="utf-8") != output:
    target.write_text(output, encoding="utf-8")
