"""What a project says about itself: its README, other texts, slides and Word documents, divided by their headings.

Files come from strangers. Slides and Word documents are ZIPs with XML inside. Their text is taken out with simple patterns, so no XML is ever
interpreted, and the size is counted while unpacking. Nothing here is a fact about the code: it is always shown as the words of the author.
"""

from __future__ import annotations

import html
import io
import re
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field

from .redact import redact

MOST_DOCUMENTS = 10
MOST_LINES = 20_000  # of one document
MOST_SECTIONS = 40  # of one document
MOST_TEXTS = 12  # paragraphs or points of one section
LONGEST = 600  # characters of one paragraph
MOST_READ = 5000  # characters of one paragraph before it is cleaned, so that no text can keep the patterns busy for long
MOST_BYTES = 3_000_000  # of one part inside a presentation, once unpacked
MOST_PARTS = 80  # slides

# What a section is about, from the words of its heading. The first match wins.
KINDS = (
    ("future", r"future|roadmap|to-?do|next steps?|upcoming|enhancements?|improvements?|planned"),
    ("limits", r"limitations?|limits?|drawbacks?|known issues?|constraints?"),
    ("challenges", r"challenges?|difficult|obstacles?|problems? (?:faced|we)|errors?|troubleshoot|lessons? learn|issues? (?:faced|solved)"),
    ("problem", r"problem|motivation|why\b|background|need for|pain"),
    ("goal", r"objectives?|goals?|aims?\b|purpose|scope"),
    ("features", r"features?|functionalit|^modules?$|(?:project|main|system|functional) modules?|what (?:it|you|users?) can|capabilit"),
    ("users", r"users?\b|audience|who (?:is|can)|stakeholders?"),
    ("setup", r"install|getting started|set-?up|usage|running|how to (?:run|use)|quick ?start|deploy|environment|prerequisites?|requirements?|commands?|scripts?|configur"),
    ("technologies", r"tech|stack|built with|tools|libraries|dependencies"),
    ("architecture", r"architecture|how it works|work ?flow|methodolog|structure|design|diagram|schema|database|api|endpoints?|implementation|algorithm"),
    ("results", r"results?|evaluation|performance|accuracy|benchmark|conclusions?|outcome|screenshots?|demo"),
    ("about", r"about|introduction|overview|abstract|description|summary|what is"),
)
KINDS = tuple((kind, re.compile(rf"\b(?:{words})", re.IGNORECASE)) for kind, words in KINDS)
HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*#*$")
POINT = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+(.+)$")
RULER = re.compile(r"^\s*(?:=+|-{3,}|\*{3,}|\|?[\s:|-]+\|?)\s*$")
LINK = re.compile(r"!?\[([^\]]{0,300})\]\([^)]{0,1000}\)")
MARKS = re.compile(r"[*_~]{1,3}(?=\S)|(?<=\S)[*_~]{1,3}")
TAGS = re.compile(r"<[^>]{0,1000}>")
# What a tool wrote into the README, not the author.
BOILERPLATE = re.compile(r"bootstrapped with|minimal setup to get React working|This template (?:should help|provides)|was generated with|"
                         r"You can learn more in the|check out the (?:Next\.js|React|Vue|Angular) ", re.IGNORECASE)
SLIDE = re.compile(r"ppt/slides/slide(\d+)\.xml")


@dataclass
class Section:
    title: str
    kind: str
    line: int  # of a text, or the number of the slide. 0: unknown
    text: list[str] = field(default_factory=list)


def read_documents(notes: dict[str, str], packed: dict[str, bytes]) -> list[dict]:
    """The nearest to the top of the project first, because a README in a folder is about that folder."""
    found = []
    texts = [p for p in notes if not p.lower().endswith(".html")]
    for path in sorted((*texts, *packed), key=lambda p: (p.count("/"), "readme" not in p.lower(), p)):
        if len(found) == MOST_DOCUMENTS:
            break
        if path in notes:
            kind, sections = "text", list(of_text(notes[path]))
        else:
            kind = "slides" if path.lower().endswith(".pptx") else "word"
            sections = list(of_slides(packed[path]) if kind == "slides" else of_word(packed[path]))
        sections = [s for s in sections if s.text][:MOST_SECTIONS]
        if sections:
            found.append({"path": path, "form": kind, "sections": [asdict(s) for s in sections]})
    return found


def kind_of(title: str) -> str:
    return next((kind for kind, words in KINDS if words.search(title)), "other")


def tidy(text: str) -> str:
    text = " ".join(redact(html.unescape(TAGS.sub(" ", text[:MOST_READ])))[0].split())
    return text if len(text) <= LONGEST else text[:LONGEST].rsplit(" ", 1)[0] + " …"


def plain(text: str) -> str:
    """Markdown without its marks. What stands in backticks stays as it is."""
    parts = LINK.sub(r"\1", text[:MOST_READ]).split("`")
    parts[::2] = [MARKS.sub("", part) for part in parts[::2]]
    return tidy("`".join(parts))


def uncommented(text: str) -> str:
    """Without `<!-- … -->`, but with the same number of lines."""
    kept, at = [], 0
    while (start := text.find("<!--", at)) >= 0 and (end := text.find("-->", start)) >= 0:
        kept += [text[at:start], "\n" * text.count("\n", start, end)]
        at = end + 3
    return "".join(kept) + text[at:]


def of_text(text: str) -> Iterator[Section]:
    """Sections of a Markdown file. Code, tables, pictures and badges are left out."""
    section, paragraph, fenced = Section("", "about", 1), [], False

    def close() -> None:
        joined = plain(" ".join(paragraph))
        if len(joined) >= 12 and len(section.text) < MOST_TEXTS and not BOILERPLATE.search(joined) and len(re.findall(r" [·|•] ", joined)) < 3:
            section.text.append(joined)
        paragraph.clear()

    for number, line in enumerate(uncommented(text).splitlines()[:MOST_LINES], 1):
        line = line[:MOST_READ]
        if line.lstrip().startswith(("```", "~~~")):
            close()
            fenced = not fenced
            continue
        if fenced:
            continue
        heading = HEADING.match(line) if len(line) < 300 else None
        if heading:
            close()
            yield section
            title = plain(heading.group(2))
            section = Section(title, kind_of(title) if len(heading.group(1)) > 1 or number > 5 else "about", number)
        elif not line.strip() or RULER.match(line) or line.lstrip().startswith(("|", "![", "[![", ">")):
            close()
        elif point := POINT.match(line):
            close()
            paragraph.append(point.group(1))
        else:
            paragraph.append(line.strip())
    close()
    yield section


def parts_of(data: bytes, wanted: re.Pattern) -> dict[int, str]:
    """The XML files whose names fit, by their number. Sizes in the header can lie, so what is read is limited."""
    found = {}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as bundle:
            for entry in bundle.infolist()[:5000]:
                match = wanted.fullmatch(entry.filename)
                if match and len(found) < MOST_PARTS and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and not entry.flag_bits & 0x1:
                    with bundle.open(entry) as part:
                        xml = part.read(MOST_BYTES + 1)
                    if len(xml) <= MOST_BYTES:
                        found[int(match.group(1)) if match.lastindex else 0] = xml.decode("utf-8", "replace")
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError, ValueError, OSError):
        return {}
    return found


def paragraphs_of(xml: str, letter: str) -> list[str]:
    """`a` in slides, `w` in Word: <a:p> holds a paragraph, <a:t> a piece of its text."""
    found = []
    for paragraph in re.split(rf"</{letter}:p>", xml):
        text = tidy("".join(html.unescape(t) for t in re.findall(rf"<{letter}:t(?: [^>]{{0,200}})?>([^<]{{0,5000}})</{letter}:t>", paragraph)))
        if text:
            found.append(text)
    return found


def of_slides(data: bytes) -> Iterator[Section]:
    """One section for each slide. Its first text is taken as its heading."""
    for number, xml in sorted(parts_of(data, SLIDE).items()):
        texts = paragraphs_of(xml, "a")
        if texts:
            yield Section(texts[0][:120], kind_of(texts[0]), number, [t for t in texts[1:] if len(t) >= 3][:MOST_TEXTS])


def of_word(data: bytes) -> Iterator[Section]:
    section = Section("", "about", 0)
    for xml in parts_of(data, re.compile(r"word/document\.xml")).values():
        for block in re.split(r"</w:p>", xml):
            text = " ".join(paragraphs_of(block + "</w:p>", "w"))
            if not text:
                continue
            if re.search(r'<w:pStyle w:val="(?:Heading|Title|berschrift)[^"]{0,60}"', block):
                yield section
                section = Section(text[:120], kind_of(text), 0)
            elif len(text) >= 3 and len(section.text) < MOST_TEXTS:
                section.text.append(text)
    yield section
