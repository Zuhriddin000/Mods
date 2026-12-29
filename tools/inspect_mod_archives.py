#!/usr/bin/env python3
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import json, hashlib, shutil

out = Path("port-analysis")
extract = out / "extracted"
if out.exists():
    shutil.rmtree(out)
extract.mkdir(parents=True)
lines = ["# JAR structure inventory", "", "Read-only inspection; no Java code executed.", ""]
for jar in sorted(Path(".").glob("*.jar")):
    lines += [f"## {jar.name}", "", f"Size: {jar.stat().st_size} bytes",
              f"SHA-256: {hashlib.sha256(jar.read_bytes()).hexdigest()}"]
    try:
        with ZipFile(jar) as z:
            names = z.namelist()
            lines += [f"Entries: {len(names)}",
                      f"Classes: {sum(x.endswith('.class') for x in names)}",
                      f"Nested jars: {sum(x.endswith('.jar') for x in names)}"]
            selected = [x for x in names if
                x.lower() in ("fabric.mod.json", "quilt.mod.json", "pack.mcmeta") or
                x.lower().endswith(".mixins.json") or x.startswith(("data/", "assets/", "META-INF/jars/"))]
            target_root = extract / jar.stem
            for name in selected:
                info = z.getinfo(name)
                if info.is_dir() or info.file_size > 20000000:
                    continue
                target = (target_root / name).resolve()
                if not target.is_relative_to(target_root.resolve()):
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(name))
            lines += [f"Extracted metadata/data/assets entries: {len(selected)}"]
            lines.extend(f"- {x}" for x in selected)
            for meta in ("fabric.mod.json", "quilt.mod.json", "pack.mcmeta"):
                if meta in names:
                    try:
                        lines += ["", f"### {meta}", json.dumps(json.loads(z.read(meta)), indent=2)[:16000]]
                    except Exception as e:
                        lines += [f"Unable to parse {meta}: {e}"]
    except BadZipFile:
        lines += ["ERROR: invalid zip/jar"]
    lines += [""]
(out / "inventory.md").write_text("\n".join(lines), encoding="utf-8")
print((out / "inventory.md").read_text(encoding="utf-8"))
