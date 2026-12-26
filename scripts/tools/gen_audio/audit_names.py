"""Compare sound names used by the game with the files in assets/audio (read only)."""
import glob
import os
import re

from build import OUT, ROOT

files = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(OUT, "**", "*.ogg"), recursive=True)}
stems = {re.sub(r"_?\d+$", "", f) for f in files}
pre = {f.split("_")[0] for f in files}
SRC = [p for d in ("scripts", "resources", "scenes", "tests") for e in ("gd", "tres", "json", "tscn")
       for p in glob.glob(os.path.join(ROOT, d, "**", "*." + e), recursive=True)]
CALL = re.compile(r"(?:AudioManager\.|\b)(play_at|play|loop_on|music|ambience|stream|_make_layer)\(([^\n]*)")


def ok(n):
    if n.endswith("*"):
        return any(re.fullmatch(re.escape(n[:-1]) + r"\d", f) for f in files)
    return n in files


used, missing, dyn = set(), {}, {}
for p in SRC:
    for k, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
        code = line.split("##")[0]
        call = "AudioManager" in code or p.endswith("audio_manager.gd")
        where = f"{os.path.relpath(p, ROOT)}:{k}"
        for s in re.findall(r'"([A-Za-z0-9_*%/.{}]+)"', code):
            if ok(s):
                used.add(s)
            elif s.split("_")[0] in pre and "_" in s and "/" not in s and "." not in s:
                missing.setdefault(s, []).append(where)
        if call and CALL.search(code) and not re.search(r'\b(?:play_at|play|loop_on|music|ambience|stream|_make_layer)\(\s*"[^"%]*"\s*[,)]', code):
            dyn[where] = code.strip()
print(len(SRC), "sources;", len(used), "names resolved")
print("\nLiterals with an audio-like prefix and no file:")
for s, w in sorted(missing.items()):
    print("  ", s, " ", w[0], f"(+{len(w) - 1})" if len(w) > 1 else "")
print("\nCalls whose name is not a plain literal:")
for w, c in dyn.items():
    print("  ", w, " ", c[:170])
cov = {f for f in files if f in used or any(u.endswith("*") and f.startswith(u[:-1]) for u in used)}
print("\nFiles no literal refers to:", len(files - cov), sorted(files - cov))
