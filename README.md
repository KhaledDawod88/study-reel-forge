# Study Reel Forge

**Study Reel Forge turns one study note into a 45-second vertical short: eight timed frames at 1080 x 1920, burned-in captions, and an mp4 you can post yourself.**

![The hook frame](samples/preview-frame.svg)

A short is a script with pictures, and both come from the same note. Writing the beats is the part that takes thought; laying out eight frames, timing the captions and encoding the video is the part that eats an evening. This repo is the small pipeline that does the second part, so the note is the only thing you have to write.

Nothing is uploaded anywhere. No channel, no account, no API key: the build produces a file and you decide where it goes.

## The sample

`samples/` is a 45-second short on the 68-95-99.7 rule, built from the opening chapters of OpenStax *Introductory Statistics 2e*: eight beats, hook to recap.

![Storyboard: the first three beats](samples/preview-storyboard.svg)

The previews are vector, written by the same build as the frames, so they never drift from the content and no binary needs to live in the repository.

## Use it

```bash
python3 build.py configs/68-95-99-7.json
```

That writes:

| File | What it is |
| --- | --- |
| `build/frames/frame-01.svg` ... | one 1080 x 1920 vector frame per beat |
| `build/short.html` | the storyboard: every frame, and a table of timings |
| `build/captions.srt` | one cue per beat, ready for any editor or player |
| `build/frames/frame-01.png` ... | the same frames rasterised, when Chrome is on the PATH |
| `build/short.mp4` | the assembled video, when Chrome and ffmpeg are both available |

Previews, and a JSON report:

```bash
python3 build.py configs/68-95-99-7.json \
  --svg-frame samples/preview-frame.svg \
  --svg-strip samples/preview-storyboard.svg \
  --report
```

`--no-video` stops after the SVG frames and the captions, which is what you want on a machine without Chrome.

## The beat sheet

```json
{
  "short": {
    "title": "The 68-95-99.7 rule",
    "series": "Statistics in 45 seconds",
    "code": "STAT 101",
    "accent": "#c2410c",
    "source": { "name": "OpenStax Introductory Statistics 2e", "license": "CC BY 4.0" },
    "beats": [
      { "kind": "hook", "seconds": 6, "heading": "Most of statistics is one picture",
        "line": "A normal curve, three bands, and three numbers." }
    ]
  }
}
```

Each beat is one frame and one caption cue. `kind` is free text and is printed as a small label (`hook`, `point`, `example`, `recap` are the ones the sample uses), and `seconds` sets how long the beat is on screen, so the total length is just the sum. The build refuses a beat with no heading or no line, because a frame with a hole in it is worse than no frame.

## Layout that survives a phone

Text sits inside a safe area: 260 px clear at the top and 340 px at the bottom, where the platform puts its own controls and captions. Headings wrap to a measured line length rather than overflowing, and every frame carries the beat number, the elapsed time and a progress bar, so a viewer who joins halfway still knows where they are.

## The look, and the byline

Every frame carries the same marks: near-black ground, one accent colour, serif headings, the beat kind, the elapsed time, a progress bar, and the byline **Khaled Dawod** in the bottom right. The accent lives in one place in the config, so a new project changes colour and keeps the layout and the byline, and a series of shorts reads as one person's work without every short looking the same.

## What is in the repository

```
build.py                        the whole pipeline, standard library only
configs/68-95-99-7.json         the sample beat sheet: 8 beats, 45 seconds
theme/reel.css                  the storyboard review page
samples/preview-frame.svg       the hook frame, vector, written by the build
samples/preview-storyboard.svg  three beats side by side, written by the build
tools/fetch_fonts.sh            optional: download the webfonts when they are available
.github/workflows/build.yml     builds the short on every push and uploads the mp4 as an artifact
```

## Requirements

Python 3.9 or newer. Chrome or Chromium to rasterise the frames, and ffmpeg to encode them; without either, the build still writes the SVG frames, the storyboard and the captions, and says what it skipped.

## License

MIT for the code. The sample script paraphrases material from OpenStax *Introductory Statistics 2e*, which is CC BY 4.0.
