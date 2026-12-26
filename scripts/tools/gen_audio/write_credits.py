"""Write documentation/AUDIO_CREDITS.md from the registry and index.json."""
import json
import os

from build import OUT, ROOT
from registry import load_all

HEAD = """# Audio credits

Every sound in `assets/audio/` is **original procedural synthesis** made for THE LAST VIGIL.
It was computed by the Python programs in `scripts/tools/gen_audio/` (numpy and scipy) and encoded to
Ogg Vorbis with ffmpeg / libvorbis.

- No recordings, sample libraries, impulse responses, downloads or third-party music were used.
- There are no voice actors and no voice cloning. The "voices" are a formant synthesiser speaking random
  syllables; they carry no words in any language. The game's dialogue is conveyed by subtitles.
- Room reverberation inside the files comes from computed impulse responses (image sources plus shaped noise).
- The music, including the seven-note tolling motif, was composed for this game as code in `gen_music.py`.
- The generators and the score were written by an AI system (Claude, by Anthropic). They were checked by
  numerical analysis and spectrograms, **not by listening**.

Published techniques used: modal synthesis, digital waveguide bowed strings with a friction curve, source-filter
speech synthesis, Poisson granular textures, Minnaert bubble resonance, N-wave thunder superposition,
ITU-R BS.1770 loudness measurement.

## Rebuilding

    cd scripts/tools/gen_audio
    python build.py                      # everything, two processes (roughly half an hour, mostly music)
    python build.py --only door_ step_   # a subset, matched by name
    python write_credits.py              # this file
    python verify.py                     # numerical checks
    python audit_names.py                # names used by the game against the files

Each file is seeded by its own path, so results are repeatable and files can be rebuilt one at a time.
`assets/audio/index.json` lists path, duration, loop flag, category and loudness for every file.

"""


def main():
    S = load_all()
    ix = {e["path"]: e for e in json.load(open(os.path.join(OUT, "index.json"), encoding="utf-8"))["sounds"]}
    o = [HEAD]
    cat = None
    for p in sorted(S):
        s = S[p]
        c, name = p.split("/")
        if c != cat:
            o.append(f"\n## {c}\n\n| File | Generator | Length | Loop | How it is made |\n|---|---|---|---|---|\n")
            cat = c
        e = ix.get(f"res://assets/audio/{p}.ogg")
        o.append(f"| `{name}.ogg` | `{s.module}.py` / `{s.fn.__name__}` | {e['duration'] if e else 0:.1f} s | {'yes' if s.loop else ''} | {s.method.replace('|', '/')} |\n")
    open(os.path.join(ROOT, "documentation", "AUDIO_CREDITS.md"), "w", encoding="utf-8", newline="\n").write("".join(o))
    print(len(S), "entries")


if __name__ == "__main__":
    main()
