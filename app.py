import io
import re
from flask import Flask, render_template, request, send_file

app = Flask(__name__)

SAMPLE_LYRICS = """[Verse 1]
Twinkle, twinkle, little star,
How I wonder what you are!
Up above the world so high,
Like a diamond in the sky.

[Chorus]
Twinkle, twinkle, little star,
How I wonder what you are!

[Verse 2]
When the blazing sun is gone,
When he nothing shines upon,
Then you show your little light,
Twinkle, twinkle, all the night.

[Verse 3]
Then the traveller in the dark
Thanks you for your tiny spark;
He could not see which way to go,
If you did not twinkle so."""

HEADER_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")


def _classify(label: str) -> str:
    low = label.lower()
    if "chorus" in low or "refrain" in low:
        return "chorus"
    if "bridge" in low:
        return "bridge"
    return "verse"


def parse_lyrics(raw: str):
    """Parse raw lyrics into a list of {label, type, lines} sections.

    Supports [Section Name] headers; otherwise splits on blank lines and
    auto-numbers verses.
    """
    if not raw or not raw.strip():
        return []

    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    has_headers = any(HEADER_RE.match(ln) for ln in lines)

    sections = []

    if has_headers:
        current = None
        for ln in lines:
            m = HEADER_RE.match(ln)
            if m:
                if current is not None:
                    sections.append(current)
                label = m.group(1).strip()
                current = {
                    "label": label,
                    "type": _classify(label),
                    "lines": [],
                }
                continue
            if current is None:
                if ln.strip() == "":
                    continue
                current = {"label": "Verse 1", "type": "verse", "lines": []}
            if ln.strip() == "" and not current["lines"]:
                continue
            current["lines"].append(ln.rstrip())
        if current is not None:
            sections.append(current)
    else:
        block = []
        verse_num = 0
        for ln in lines:
            if ln.strip() == "":
                if block:
                    verse_num += 1
                    sections.append({
                        "label": f"Verse {verse_num}",
                        "type": "verse",
                        "lines": block,
                    })
                    block = []
            else:
                block.append(ln.rstrip())
        if block:
            verse_num += 1
            sections.append({
                "label": f"Verse {verse_num}",
                "type": "verse",
                "lines": block,
            })

    cleaned = []
    for s in sections:
        while s["lines"] and s["lines"][-1].strip() == "":
            s["lines"].pop()
        if s["lines"]:
            cleaned.append(s)
    return cleaned


def _sanitize_filename(name: str) -> str:
    name = (name or "lyrics").strip()
    name = re.sub(r"[^A-Za-z0-9._ -]+", "", name)
    name = re.sub(r"\s+", "_", name)
    return name or "lyrics"


def _render_sheet(form):
    title = form.get("title", "").strip() or "Untitled Song"
    artist = form.get("artist", "").strip()
    theme = form.get("theme", "sunshine")
    if theme not in {"sunshine", "ocean", "garden", "storybook"}:
        theme = "sunshine"
    font_size = form.get("font_size", "large")
    if font_size not in {"medium", "large", "xlarge"}:
        font_size = "large"
    raw_lyrics = form.get("lyrics", "")
    sections = parse_lyrics(raw_lyrics)
    return render_template(
        "lyric_sheet.html",
        title=title,
        artist=artist,
        theme=theme,
        font_size=font_size,
        sections=sections,
    )


@app.route("/")
def index():
    return render_template("index.html", sample_lyrics=SAMPLE_LYRICS)


@app.route("/preview", methods=["POST"])
def preview():
    html = _render_sheet(request.form)
    return html


FONT_SIZES = {"medium": 18, "large": 22, "xlarge": 28}


def _build_pdf(form) -> bytes:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.units import inch
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        KeepTogether,
    )

    title = form.get("title", "").strip() or "Untitled Song"
    artist = form.get("artist", "").strip()
    font_size_key = form.get("font_size", "large")
    body_size = FONT_SIZES.get(font_size_key, FONT_SIZES["large"])
    sections = parse_lyrics(form.get("lyrics", ""))

    label_size = body_size + 2
    title_size = int(body_size * 1.8)
    artist_size = max(10, int(body_size * 0.65))
    leading = body_size * 1.5  # 1.5x line spacing for early readers

    title_style = ParagraphStyle(
        "Title",
        fontName="Helvetica-Bold",
        fontSize=title_size,
        leading=title_size * 1.2,
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    artist_style = ParagraphStyle(
        "Artist",
        fontName="Helvetica-Oblique",
        fontSize=artist_size,
        leading=artist_size * 1.2,
        alignment=TA_CENTER,
        textColor="#555555",
        spaceAfter=20,
    )
    label_style = ParagraphStyle(
        "Label",
        fontName="Helvetica-Bold",
        fontSize=label_size,
        leading=label_size * 1.2,
        alignment=TA_LEFT,
        spaceAfter=6,
    )
    verse_line_style = ParagraphStyle(
        "VerseLine",
        fontName="Helvetica",
        fontSize=body_size,
        leading=leading,
        alignment=TA_LEFT,
    )
    chorus_line_style = ParagraphStyle(
        "ChorusLine",
        fontName="Helvetica-Bold",
        fontSize=body_size,
        leading=leading,
        alignment=TA_LEFT,
        leftIndent=24,
    )
    bridge_line_style = ParagraphStyle(
        "BridgeLine",
        fontName="Helvetica-Oblique",
        fontSize=body_size,
        leading=leading,
        alignment=TA_LEFT,
        leftIndent=12,
    )

    def _line_style(section_type):
        if section_type == "chorus":
            return chorus_line_style
        if section_type == "bridge":
            return bridge_line_style
        return verse_line_style

    def _escape(text):
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    story = []
    story.append(Paragraph(_escape(title), title_style))
    if artist:
        story.append(Paragraph(_escape(artist), artist_style))
    else:
        story.append(Spacer(1, 14))

    for section in sections:
        block = [Paragraph(_escape(section["label"]), label_style)]
        line_style = _line_style(section["type"])
        for line in section["lines"]:
            text = _escape(line) if line.strip() else "&nbsp;"
            block.append(Paragraph(text, line_style))
        block.append(Spacer(1, body_size))
        story.append(KeepTogether(block))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=title,
        author=artist or "",
    )
    doc.build(story)
    return buf.getvalue()


@app.route("/generate", methods=["POST"])
def generate():
    pdf_bytes = _build_pdf(request.form)
    title = request.form.get("title", "lyrics")
    filename = f"{_sanitize_filename(title)}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
