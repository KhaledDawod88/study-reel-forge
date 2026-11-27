#!/usr/bin/env python3
"""
Study Reel Forge: turn one study note into a vertical study short.

    python3 build.py configs/68-95-99-7.json
    python3 build.py configs/68-95-99-7.json --svg-frame samples/preview-frame.svg \
                                             --svg-strip samples/preview-storyboard.svg

The config holds the beats of the short: a kind (hook, point, example, recap), a
heading, one line of script, and how long that beat is on screen. The build writes:

    build/frames/frame-01.svg ...   one 1080 x 1920 vector frame per beat
    build/short.html                the whole storyboard on one page, with timings
    build/captions.srt              timed captions, one cue per beat
    build/frames/frame-01.png ...   PNG frames, when Chrome is available
    build/short.mp4                 the assembled video, when Chrome and ffmpeg are

Nothing is uploaded anywhere: the point is a short you can post yourself, built
from text you already wrote. Free tools only: Python standard library, headless
Chrome for the raster, ffmpeg for the encode.
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
W, H = 1080, 1920          # vertical frame
SAFE_TOP, SAFE_BOTTOM = 260, 340   # keep text clear of platform chrome
BYLINE = "Khaled Dawod"            # the maker's mark on every frame


def esc(text: str) -> str:
    keep = {"<b>", "</b>", "<i>", "</i>"}
    out = html.escape(str(text), quote=False)
    for tag in keep:
        out = out.replace(html.escape(tag, quote=False), tag)
    return out


_NAMED = {"&middot;": "&#183;", "&nbsp;": "&#160;", "&mdash;": "&#8212;", "&rarr;": "&#8594;"}


def xml_safe(svg: str) -> str:
    """SVG is parsed as XML, which knows only five named entities."""
    for name, ref in _NAMED.items():
        svg = svg.replace(name, ref)
    return svg


def find_chrome() -> str | None:
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        path = shutil.which(name)
        if path:
            return path
    return None


def wrap(text: str, width: int, limit: int = 6) -> list[str]:
    words, lines, line = str(text).split(), [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if len(candidate) > width and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines[:limit]


def load_short(path: Path) -> dict:
    short = json.loads(path.read_text(encoding="utf-8"))["short"]
    beats = short.get("beats") or []
    if not beats:
        raise SystemExit(f"{path} has no beats.")
    for i, beat in enumerate(beats, start=1):
        for field in ("heading", "line"):
            if not str(beat.get(field, "")).strip():
                raise SystemExit(f"beat {i} is missing its {field}.")
        beat.setdefault("kind", "point")
        beat.setdefault("seconds", 5)
    return short


def total_seconds(short: dict) -> int:
    return sum(int(b["seconds"]) for b in short["beats"])


def frame_svg(short: dict, beat: dict, index: int) -> str:
    accent = short.get("accent", "#c2410c")
    ink, muted, panel = "#f6f5f2", "#9aa3ad", "#151a21"
    n = len(short["beats"])
    heading_lines = wrap(beat["heading"], 18, 4)
    line_lines = wrap(beat["line"], 34, 6)
    kind = beat["kind"].upper()
    y = SAFE_TOP + 120
    heading_svg = "".join(
        f'<text x="96" y="{y + i * 96}" font-family="Georgia, serif" font-size="86" font-weight="600" fill="{ink}">{html.escape(t)}</text>'
        for i, t in enumerate(heading_lines)
    )
    y2 = y + len(heading_lines) * 96 + 60
    line_svg = "".join(
        f'<text x="96" y="{y2 + i * 62}" font-family="Georgia, serif" font-size="46" fill="{muted}">{html.escape(t)}</text>'
        for i, t in enumerate(line_lines)
    )
    dots = "".join(
        f'<rect x="{96 + i * 34}" y="{H - SAFE_BOTTOM - 40}" width="22" height="6" rx="3" fill="{accent if i == index - 1 else "#2b333d"}"/>'
        for i in range(n)
    )
    elapsed = sum(int(b["seconds"]) for b in short["beats"][: index - 1])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{html.escape(beat['heading'])}">
  <rect width="{W}" height="{H}" fill="#0b0e13"/>
  <rect x="0" y="0" width="{W}" height="14" fill="{accent}"/>
  <rect x="96" y="{SAFE_TOP - 96}" width="{W - 192}" height="1" fill="#232b34"/>
  <text x="96" y="{SAFE_TOP - 118}" font-family="Helvetica, Arial, sans-serif" font-size="30" letter-spacing="6" fill="{accent}">{esc(short['series'].upper())}</text>
  <text x="{W - 96}" y="{SAFE_TOP - 118}" text-anchor="end" font-family="Helvetica, Arial, sans-serif" font-size="30" letter-spacing="4" fill="{muted}">{index:02d} / {n:02d}</text>
  <text x="96" y="{SAFE_TOP + 40}" font-family="Helvetica, Arial, sans-serif" font-size="28" letter-spacing="8" fill="{muted}">{kind}</text>
  {heading_svg}
  {line_svg}
  <rect x="96" y="{H - SAFE_BOTTOM + 40}" width="{W - 192}" height="1" fill="#232b34"/>
  <text x="96" y="{H - SAFE_BOTTOM + 96}" font-family="Helvetica, Arial, sans-serif" font-size="28" fill="{panel}">&#160;</text>
  <text x="96" y="{H - SAFE_BOTTOM + 96}" font-family="Helvetica, Arial, sans-serif" font-size="26" fill="{muted}">{esc(short['code'])} &#183; {elapsed:02d}s</text>
  <text x="{W - 96}" y="{H - SAFE_BOTTOM + 96}" text-anchor="end" font-family="Helvetica, Arial, sans-serif" font-size="26" letter-spacing="2" fill="{muted}">{BYLINE}</text>
  {dots}
</svg>
"""


def strip_svg(short: dict) -> str:
    """Three beats side by side as one landscape strip, for a preview image."""
    accent = short.get("accent", "#c2410c")
    ink, muted = "#f6f5f2", "#9aa3ad"
    picked = short["beats"][:3]
    cols = []
    for i, beat in enumerate(picked):
        x = i * 460
        heading = wrap(beat["heading"], 14, 3)
        line = wrap(beat["line"], 22, 4)
        cols.append(
            f'<rect x="{x}" y="0" width="440" height="470" fill="#0b0e13"/>'
            f'<rect x="{x}" y="0" width="440" height="8" fill="{accent}"/>'
            f'<text x="{x + 32}" y="70" font-family="Helvetica, Arial, sans-serif" font-size="13" letter-spacing="4" fill="{muted}">{beat["kind"].upper()} &#183; {beat["seconds"]}s</text>'
            + "".join(
                f'<text x="{x + 32}" y="{140 + j * 40}" font-family="Georgia, serif" font-size="32" fill="{ink}">{html.escape(t)}</text>'
                for j, t in enumerate(heading)
            )
            + "".join(
                f'<text x="{x + 32}" y="{300 + j * 30}" font-family="Georgia, serif" font-size="21" fill="{muted}">{html.escape(t)}</text>'
                for j, t in enumerate(line)
            )
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1380 470" width="1380" height="470" role="img" aria-label="Storyboard: three beats of the short">
  <rect width="1380" height="470" fill="#0b0e13"/>
  {''.join(cols)}
  <text x="32" y="446" font-family="Helvetica, Arial, sans-serif" font-size="13" letter-spacing="3" fill="{accent}">{BYLINE.upper()}</text>
</svg>
"""


def captions(short: dict) -> str:
    cues, t = [], 0.0
    for i, beat in enumerate(short["beats"], start=1):
        start, end = t, t + int(beat["seconds"])
        cues.append(f"{i}\n{stamp(start)} --> {stamp(end)}\n{beat['heading']}. {beat['line']}\n")
        t = end
    return "\n".join(cues)


def stamp(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    ms = int(round((seconds - int(seconds)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def storyboard_html(short: dict, frame_dir: Path) -> str:
    css = (ROOT / "theme/reel.css").read_text(encoding="utf-8")
    rows = "".join(
        f"<tr><td>{i:02d}</td><td>{esc(b['kind'])}</td><td>{esc(b['heading'])}</td>"
        f"<td>{esc(b['line'])}</td><td>{b['seconds']}s</td></tr>"
        for i, b in enumerate(short["beats"], start=1)
    )
    frames = "".join(
        f"<figure><img src='frames/frame-{i:02d}.svg' alt='{esc(b['heading'])}'><figcaption>{i:02d} &middot; {esc(b['kind'])} &middot; {b['seconds']}s</figcaption></figure>"
        for i, b in enumerate(short["beats"], start=1)
    )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{esc(short['title'])} &middot; storyboard</title><style>{css}</style></head><body>
<header>
  <div class="eyebrow">{esc(short['series'])} &middot; {esc(short['code'])}</div>
  <h1>{esc(short['title'])}</h1>
  <p class="meta">{len(short['beats'])} beats &middot; {total_seconds(short)} seconds &middot; 1080 &times; 1920</p>
</header>
<section class="frames">{frames}</section>
<section class="table">
  <h2>Timings</h2>
  <table><thead><tr><th>#</th><th>kind</th><th>heading</th><th>line</th><th>on screen</th></tr></thead>
  <tbody>{rows}</tbody></table>
</section>
<footer>Script and frames from {esc(short['source']['name'])} ({esc(short['source']['license'])}). Nothing is uploaded: post it yourself.</footer>
</body></html>"""


def render_pngs(short: dict, frame_dir: Path, chrome: str) -> list[Path]:
    pngs = []
    for i, _beat in enumerate(short["beats"], start=1):
        svg = frame_dir / f"frame-{i:02d}.svg"
        png = frame_dir / f"frame-{i:02d}.png"
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
             f"--window-size={W},{H}", f"--screenshot={png}", svg.as_uri()],
            capture_output=True, text=True,
        )
        if png.exists():
            pngs.append(png)
    return pngs


def assemble(short: dict, frame_dir: Path, pngs: list[Path], out: Path) -> bool:
    if not shutil.which("ffmpeg") or len(pngs) != len(short["beats"]):
        return False
    listing = frame_dir / "concat.txt"
    lines = []
    for png, beat in zip(pngs, short["beats"]):
        lines.append(f"file '{png.name}'")
        lines.append(f"duration {int(beat['seconds'])}")
    lines.append(f"file '{pngs[-1].name}'")
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
         "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", str(out)],
        capture_output=True, text=True, cwd=frame_dir,
    )
    return out.exists()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a vertical study short from a beat sheet.")
    parser.add_argument("config", nargs="?", default="configs/68-95-99-7.json")
    parser.add_argument("--out", default="build")
    parser.add_argument("--svg-frame", default=None)
    parser.add_argument("--svg-strip", default=None)
    parser.add_argument("--no-video", action="store_true")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()

    short = load_short(ROOT / args.config)
    out_dir = ROOT / args.out
    frame_dir = out_dir / "frames"
    frame_dir.mkdir(parents=True, exist_ok=True)

    for i, beat in enumerate(short["beats"], start=1):
        (frame_dir / f"frame-{i:02d}.svg").write_text(xml_safe(frame_svg(short, beat, i)), encoding="utf-8")
    (out_dir / "short.html").write_text(storyboard_html(short, frame_dir), encoding="utf-8")
    (out_dir / "captions.srt").write_text(captions(short), encoding="utf-8")

    if args.svg_frame:
        target = ROOT / args.svg_frame
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(xml_safe(frame_svg(short, short["beats"][0], 1)), encoding="utf-8")
        print(f"svg    {target.relative_to(ROOT)}")
    if args.svg_strip:
        target = ROOT / args.svg_strip
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(xml_safe(strip_svg(short)), encoding="utf-8")
        print(f"svg    {target.relative_to(ROOT)}")

    print(f"frames {len(short['beats'])} svg in {frame_dir.relative_to(ROOT)}")
    print(f"srt    {(out_dir / 'captions.srt').relative_to(ROOT)}")
    print(f"html   {(out_dir / 'short.html').relative_to(ROOT)}")

    video = out_dir / "short.mp4"
    pngs: list[Path] = []
    chrome = find_chrome()
    if args.no_video:
        print("video  skipped (--no-video)")
    elif not chrome:
        print("video  skipped: no Chrome on the PATH, so the frames stay vector")
    else:
        pngs = render_pngs(short, frame_dir, chrome)
        print(f"png    {len(pngs)} frames")
        if assemble(short, frame_dir, pngs, video):
            print(f"mp4    {video.relative_to(ROOT)}  ({video.stat().st_size // 1024} KB)")
        else:
            print("video  skipped: ffmpeg not available, the PNG frames and the SRT are ready to assemble")

    if args.report:
        print(json.dumps({
            "title": short["title"],
            "beats": len(short["beats"]),
            "seconds": total_seconds(short),
            "kinds": [b["kind"] for b in short["beats"]],
            "video": video.exists(),
        }, indent=2))


if __name__ == "__main__":
    main()
