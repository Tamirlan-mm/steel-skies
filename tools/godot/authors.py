"""Who made what is heard and seen in the Godot game, as a text that lies beside it: authors.py <out.txt>
It is the game's own part of public/media/CREDITS.md, the tables turned into lines."""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parents[2]
text = (root / "public/media/CREDITS.md").read_text(encoding="utf-8")
part = text.split("<!-- godot:begin", 1)[1].split("-->", 1)[1].split("<!-- godot:end", 1)[0]
used = re.search(r"From the list above the game also uses ([^.]+)\.", part.replace("\n", " ")).group(1)
names = [n for n in re.split(r",\s*|\s+and\s+", used) if n]
out = ["Tiger 131 и Т-34-85: чьи записи, картинки и программы в игре", "",
       "Лицензии: CC0 — отдано в общее пользование; CC BY — можно с указанием автора, поэтому они здесь названы.", ""]
for line in part.strip().splitlines():
    if line.startswith("From the list above"):
        for n in names:
            row = next(l for l in text.splitlines() if l.startswith(f"| {n} |"))
            c = [x.strip() for x in row.strip("|").split("|")]
            out.append(f"  {c[0]} — {c[1]} — {c[2]} (CC0)")
        continue
    if line.startswith("rock_face_03, stone_wall"):
        continue
    if re.match(r"^\|[-| ]+\|$", line) or line.startswith(("| Asset |", "| Id |")):
        continue
    if line.startswith("|"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        line = "  " + " — ".join(f"https://freesound.org/s/{x}/" if i == 0 and x.isdigit() else x for i, x in enumerate(c))
    line = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", line.lstrip("#").strip() if line.startswith("#") else line)
    out.append(line.replace("`", ""))
pathlib.Path(sys.argv[1]).write_text("\ufeff" + "\r\n".join(out) + "\r\n", encoding="utf-8", newline="")
