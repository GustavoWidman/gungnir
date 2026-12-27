"""Draws the readme's charts from the numbers the paper reports. Run from the
repository root after paper/analysis has written them:

    python3 docs/charts.py

Reads paper/data/numbers.json and writes docs/img/<chart>-{light,dark}.svg. Prints
the text that stands in for each chart, for its `alt`.
"""

import json
from html import escape
from pathlib import Path

DOCS = Path(__file__).resolve().parent
INDEX = json.loads((DOCS.parent / "paper" / "data" / "numbers.json").read_text())["index"]

THEMES = {
    "light": {"page": "#ffffff", "ink": "#1f2328", "muted": "#59636e", "line": "#d1d9e0",
              "ours": "#a86f00", "other": "#6e7b8c", "over": "#d99a1c", "under": "#5b7fb5"},
    "dark": {"page": "#0d1117", "ink": "#f0f6fc", "muted": "#9198a1", "line": "#3d444d",
             "ours": "#dba53f", "other": "#8b98a9", "over": "#c08a22", "under": "#4a72ad"},
}
NAMES = {"cpp": "c++"}
DIMENSIONS = {
    "pass": "passes the tests",
    "tokens": "fewer tokens",
    "time": "shorter sessions",
    "speed": "faster programs",
    "simplicity": "simpler code",
}
LANGUAGES = sorted(INDEX["all"], key=lambda language: -INDEX["all"][language]["score"])
MODELS = [key for key in INDEX if key not in ("all", "dimensions")]
WIDTH = 600


def name(language):
    return NAMES.get(language, language)


def text(x, y, content, color, size=15, weight=400, anchor="start"):
    return (
        f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" font-weight="{weight}"'
        f' text-anchor="{anchor}">{escape(content)}</text>'
    )


def write(chart, draw, spoken):
    for theme, ink in THEMES.items():
        parts, height = draw(ink)
        (DOCS / "img" / f"{chart}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}"'
            f' viewBox="0 0 {WIDTH} {height}" role="img"'
            ' font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', \'Noto Sans\','
            ' Helvetica, Arial, sans-serif">\n'
            f"<title>{escape(spoken)}</title>\n" + "\n".join(parts) + "\n</svg>\n"
        )
    print(f"{chart}: {spoken}\n")


def index(ink):
    """A lane per language: a small dot per model, a large one for all of them."""
    left, right, low, high, row, top = 112, 548, 40, 170, 34, 64
    bottom = top + row * len(LANGUAGES)

    def x(score):
        return left + (score - low) / (high - low) * (right - left)

    parts = [text(0, 17, "how well agents do in each language", ink["ink"], 16, 600)]
    parts += [
        f'<circle cx="{left + 4}" cy="37" r="3.5" fill="{ink["other"]}"/>',
        text(left + 14, 42, "one model", ink["muted"], 14),
        f'<circle cx="{left + 104}" cy="37" r="7" fill="{ink["other"]}"/>',
        text(left + 118, 42, "all nine", ink["muted"], 14),
    ]
    for score in (50, 100, 150):
        parts.append(
            f'<path d="M{x(score):.1f} {top - 6}V{bottom + 2}" stroke="{ink["line"]}"'
            + ("" if score == 100 else ' stroke-dasharray="2 5"') + "/>"
        )
        label = "100, the average language" if score == 100 else str(score)
        parts.append(text(x(score), bottom + 20, label, ink["muted"], 14, 400, "middle"))
    for place, language in enumerate(LANGUAGES):
        y, first = top + row * (place + 0.5), place == 0
        color, weight = ink["ours" if first else "other"], 600 if first else 400
        parts.append(text(0, y + 5, name(language), ink["ink"], 15, weight))
        for model in MODELS:
            parts.append(
                f'<circle cx="{x(INDEX[model][language]["score"]):.1f}" cy="{y:g}" r="3.5"'
                f' fill="{color}" fill-opacity=".75"/>'
            )
        overall = INDEX["all"][language]["score"]
        parts.append(
            f'<circle cx="{x(overall):.1f}" cy="{y:g}" r="7" fill="{color}"'
            f' stroke="{ink["page"]}" stroke-width="2"/>'
        )
        parts.append(text(WIDTH, y + 5, f"{overall:.0f}", ink["ink"], 15, weight, "end"))
    return parts, bottom + 28


def measurements(ink):
    """The five scores an index is made of, darker the farther from the average."""
    left, top, row, gap = 100, 78, 32, 2
    column = (WIDTH - left) / len(DIMENSIONS)
    parts = [text(0, 17, "what each score is made of", ink["ink"], 16, 600)]
    for place, words in enumerate(DIMENSIONS.values()):
        first, _, rest = words.partition(" ")
        middle = left + column * (place + 0.5)
        parts.append(text(middle, 48, first, ink["muted"], 14, 400, "middle"))
        parts.append(text(middle, 65, rest, ink["muted"], 14, 400, "middle"))
    for line, language in enumerate(LANGUAGES):
        y, weight = top + row * line, 600 if line == 0 else 400
        parts.append(text(0, y + row / 2 + 5, name(language), ink["ink"], 15, weight))
        for place, dimension in enumerate(DIMENSIONS):
            score = INDEX["dimensions"][dimension][language]["score"]
            strength = min(1, abs(score - 100) / 84) * 0.72
            parts.append(
                f'<rect x="{left + column * place + gap / 2:g}" y="{y + gap / 2:g}"'
                f' width="{column - gap:g}" height="{row - gap}" rx="3"'
                f' fill="{ink["over" if score >= 100 else "under"]}"'
                f' fill-opacity="{strength:.2f}"/>'
            )
            parts.append(
                text(left + column * (place + 0.5), y + row / 2 + 5, f"{score:.0f}",
                     ink["ink"], 15, weight, "middle")
            )
    return parts, top + row * len(LANGUAGES) + 4


write(
    "index",
    index,
    "the gungnir index of each language over all nine models, where 100 is the average language: "
    + ", ".join(f"{name(l)} {INDEX['all'][l]['score']:.0f}" for l in LANGUAGES)
    + f". {name(LANGUAGES[0])} is also first for each model on its own.",
)
assert all(max(LANGUAGES, key=lambda l: INDEX[m][l]["score"]) == LANGUAGES[0] for m in MODELS)
write(
    "measurements",
    measurements,
    "the five scores behind each language's index, 100 being the average language. "
    + ". ".join(
        f"{name(l)}: "
        + ", ".join(f"{w} {INDEX['dimensions'][d][l]['score']:.0f}" for d, w in DIMENSIONS.items())
        for l in LANGUAGES
    )
    + ".",
)
