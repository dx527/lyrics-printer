# lyrics-printer

A tiny Flask app that turns pasted song lyrics into kid-friendly printable PDFs
with chunky type and clear section breaks.

## Setup

No system dependencies required — PDFs are generated with [ReportLab](https://www.reportlab.com/),
which is a pure Python wheel.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000>.

## How it works

- The left column has the controls (title, artist, theme, font size, lyrics
  textarea). The right column shows a live HTML preview of the printable sheet.
- **Update Preview** re-renders the iframe; **Download PDF** generates the PDF
  via ReportLab and triggers a download.
- The app comes pre-filled with *Twinkle Twinkle Little Star* as a sample.

### Section syntax

Mark sections by putting a header on its own line:

```
[Verse 1]
Twinkle, twinkle, little star...

[Chorus]
Twinkle, twinkle, little star...

[Bridge]
...
```

- Headers containing **chorus** or **refrain** are tagged as choruses
  (rendered in **bold + indented** in the PDF so they stand out).
- Headers containing **bridge** get italic + a slight indent.
- Anything else is treated as a verse (regular weight, flush left).
- If you paste lyrics with no headers at all, blank lines split the song into
  verses and they're auto-numbered "Verse 1", "Verse 2", ...

## Themes

The HTML preview supports four warm themes — `sunshine`, `ocean`, `garden`,
`storybook` — that change colors and corner decorations on screen. The PDF
itself is intentionally clean: black text on white, Helvetica, no decorations.

Three font sizes are available: medium (18pt), large (22pt, default), and
xlarge (28pt) — handy for early readers.

## Where to get lyrics

This app intentionally does **not** scrape lyrics — most major lyrics sites
forbid it in their terms of service. You'll need to paste lyrics in by hand.

For children's songs, hymns, and other public-domain material, try:

- [Mama Lisa's World](https://www.mamalisa.com/) — children's songs and rhymes
  from around the world
- [Hymnary.org](https://hymnary.org/) — large catalog of hymn texts
- [Project Gutenberg](https://www.gutenberg.org/) — books of poetry and song
  lyrics in the public domain
- [Wikisource](https://wikisource.org/) — public-domain texts including many
  traditional songs

## Extension ideas

- **Save songs locally** — back the app with SQLite so a parent can build up a
  little library and pick from saved songs.
- **Syllable splitting** — use [pyphen](https://pyphen.org/) to insert soft
  hyphens for early readers learning to chunk words.
- **Image uploads** — let kids attach a drawing or a clip-art image at the top
  of each sheet.
- **Songbook mode** — combine multiple songs into a single PDF with a cover
  page and table of contents.
- **Chord notation** — parse inline `[C]` chord markers and render them above
  the matching syllable, like a worship/folk lead sheet.

## Project layout

```
lyrics-printer/
├── app.py                # Flask app + parse_lyrics() + ReportLab PDF builder
├── requirements.txt
├── README.md
├── templates/
│   ├── index.html        # Two-column UI with live preview
│   └── lyric_sheet.html  # Themed HTML preview sheet
└── output/               # (Reserved for future: saved PDFs)
```
