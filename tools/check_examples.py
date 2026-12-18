"""Repo hygiene check. Exits nonzero with a plain message per problem.

Checks:
  1. every path listed in examples.json exists
  2. every media file in the repo is listed in examples.json (no orphans)
  3. no two clips have identical content (duplicate folders; shared stills are fine)
  4. every example has technique, atlas_card, film, how, watch, pitch, files
  5. every README link to a local path resolves
  6. every folder starting with pdoom- is named in the README credits
  7. LICENSE exists and the README says the sound is not covered
"""
import hashlib, json, re, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
problems = []
examples = json.loads((root / "examples.json").read_text(encoding="utf-8"))
readme = (root / "README.md").read_text(encoding="utf-8")

listed = set()
for e in examples:
    for k in ("technique", "atlas_card", "film", "how", "watch", "pitch", "files"):
        if not e.get(k):
            problems.append(f"example '{e.get('technique', '?')}' is missing field '{k}'")
    for f in e.get("files", []):
        listed.add(f)
        if not (root / f).is_file():
            problems.append(f"examples.json lists a missing file: {f}")

tracked = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
media = [t for t in tracked if t.lower().endswith((".mp4", ".jpg", ".png", ".gif"))]
for m in media:
    if m not in listed:
        problems.append(f"file not listed in examples.json: {m}")

seen = {}
for m in [x for x in media if x.endswith('.mp4')]:
    p = root / m
    if p.is_file():
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h in seen:
            problems.append(f"identical content: {m} and {seen[h]}")
        seen[h] = m

for target in re.findall(r"\]\((?!https?:)([^)#\s]+)\)", readme):
    if not (root / target).exists():
        problems.append(f"README links to a missing path: {target}")

for folder in sorted({Path(f).parts[1] for f in listed if len(Path(f).parts) > 2 and Path(f).parts[1].startswith("pdoom-")}):
    if folder not in readme:
        problems.append(f"pdoom- folder not named in README credits: {folder}")

if not (root / "LICENSE").is_file():
    problems.append("LICENSE is missing")
if "soundtracks or voices" not in readme:
    problems.append("README no longer says the sound is not covered by the licence")

if problems:
    print(f"{len(problems)} problem(s):")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print(f"OK: {len(examples)} examples, {len(media)} media files")
