"""HTML source of the screens PDF ("What it looks like" / "Jak to wygląda"), one shot per A4 landscape page.

Every caption says only what the tool does in code; the address of that code is in `SOURCES` (kept out of
the printed page, listed in the review table). Images come from a directory given on the command line,
named shot-<n>-<lang>.png; a missing image fails the build instead of shipping an empty frame.

Usage: python3 src/docs/screens_pdf.py <image-dir> <out-dir>
       -> <out-dir>/screens-en.html, <out-dir>/screens-pl.html (render with a headless browser to PDF)
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "dist" / "assets"

SHOTS = [
    {"en": ("3D map with area measurement",
            "A polygon drawn over 3D terrain and its area, computed on the globe – in the same view as the operational data."),
     "pl": ("Mapa 3D z pomiarem powierzchni",
            "Obrys wielokąta na terenie 3D i jego powierzchnia liczona na kuli ziemskiej – w tym samym widoku co dane operacyjne.")},
    {"en": ("A plain-language question becomes a filter",
            "A question about time, place or radius becomes a filter that narrows the map and the other views at once."),
     "pl": ("Pytanie zwykłym językiem zamienia się w filtr",
            "Pytanie o czas, miejsce albo promień zamienia się w filtr, który od razu zawęża mapę i pozostałe widoki.")},
    {"en": ("Moving objects with their track",
            "A list of tracked objects with position and speed; for each one you can switch on its track and a forecast of its position."),
     "pl": ("Obiekty w ruchu ze śladem trasy",
            "Lista śledzonych obiektów z położeniem i prędkością; dla każdego można włączyć ślad trasy i prognozę położenia.")},
    {"en": ("A data rule in the form",
            "A rule written in FEEL, the DMN standard, stops a wrong entry in the form, and the same rule guards every save."),
     "pl": ("Reguła danych w formularzu",
            "Reguła zapisana w FEEL, standardzie DMN, zatrzymuje błędny wpis już w formularzu, a ta sama reguła pilnuje każdego zapisu.")},
    {"en": ("Process configuration as a diagram",
            "States and transitions, with the roles allowed to take them, drawn straight from the action definitions the process runs on; when a definition changes, the diagram follows."),
     "pl": ("Konfiguracja procesu jako diagram",
            "Stany i przejścia z rolami, które mogą je wykonać, rysowane wprost z definicji akcji, na których działa proces; po zmianie definicji diagram się odświeża.")},
    {"en": ("Data lineage",
            "Where a data set comes from and where it goes, built from the lineage recorded with every operation."),
     "pl": ("Pochodzenie danych",
            "Skąd pochodzi zbiór i dokąd trafia, z pochodzenia zapisywanego przy każdej operacji.")},
    {"en": ("Nearest objects and distances",
            "A chosen point, the nearest objects of a selected layer and the distance to each; the same tool draws buffers, finds objects within a radius and intersects areas."),
     "pl": ("Najbliższe obiekty i odległości",
            "Wskazany punkt, najbliższe obiekty z wybranej warstwy i odległość do każdego; to samo narzędzie rysuje bufory, szuka obiektów w promieniu i przecina obszary.")},
]

# Review table only (standard §7 step 3) — not printed.
SOURCES = [
    "AmethisUI widgets/core/src/map-floating/MapMeasureTools.tsx (distance and area; polygon area on the sphere)",
    "AmethisUI shell/src/copilot/nl-drilldown.ts (question -> filter, incl. geometry; LLM instruction or rules parser)",
    "AmethisUI widgets/core/src/map-floating/TrackedObjectsPanel.tsx (position, speed, trail and forecast toggles)",
    "AmethisUI widgets/core/src/form-feel-engine.ts (FEEL predicates in forms); site Start section 05 (same rule on save)",
    "AmethisUI shell/src/pages/admin/workflow-graph/WorkflowGraphPage.tsx (System.Workflow.PActionDefs, live update)",
    "AmethisUI shell/src/dashboard/adapters/DpLineageAdapter.tsx (System.Data.PDataLineage); site gv_h2",
    "AmethisUI widgets/core/src/SpatialAnalysisWidget (turf-engine.ts: buffer, within radius, nearest, intersect)",
]

TEXT = {
    "en": {"title": "What it looks like", "lede": "Seven screens of the Amethis platform.",
           "note": "Screenshots of the running platform: a demonstration application with synthetic data.",
           "foot": "Amethis · what it looks like", "rights": "All rights reserved © Amethis 2026", "synthetic": "synthetic data"},
    "pl": {"title": "Jak to wygląda", "lede": "Siedem ekranów platformy Amethis.",
           "note": "Zrzuty z działającej platformy: aplikacja demonstracyjna na danych syntetycznych.",
           "foot": "Amethis · jak to wygląda", "rights": "Wszelkie prawa zastrzeżone © Amethis 2026", "synthetic": "dane syntetyczne"},
}

CSS = """
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; background: #0b0a12; color: #f0f0f2; font-family: Inter, system-ui, sans-serif; }
.page { width: 297mm; height: 210mm; padding: 12mm 14mm 10mm; display: flex; flex-direction: column; page-break-after: always; }
.page:last-child { page-break-after: auto; }
.k { font: 600 9pt 'Titillium Web', sans-serif; letter-spacing: .08em; text-transform: uppercase; color: #c4b5fd; }
h1 { font: 600 40pt/1.05 'Titillium Web', sans-serif; margin: 40mm 0 6mm; }
h2 { font: 600 17pt/1.2 'Titillium Web', sans-serif; margin: 2mm 0 2mm; }
.lede { font-size: 14pt; color: #d6d3e0; margin: 0 0 4mm; }
.note { font-size: 10pt; color: #a9a4b8; }
figure { margin: 0; flex: 1; display: flex; flex-direction: column; min-height: 0; }
figure img { flex: 1; min-height: 0; width: 100%; object-fit: contain; object-position: center top; }
figcaption { font-size: 10.5pt; line-height: 1.45; color: #d6d3e0; margin-top: 3mm; }
figcaption em { font-style: normal; color: #a9a4b8; }
footer { display: flex; justify-content: space-between; font-size: 8pt; color: #8a8598; margin-top: 3mm; }
"""


def build(lang: str, images: Path) -> str:
    t = TEXT[lang]
    e = html.escape
    pages = [f"""<section class="page"><div class="k">Amethis</div><h1>{e(t['title'])}</h1>
<p class="lede">{e(t['lede'])}</p><p class="note">{e(t['note'])}</p><div style="flex:1"></div>
<footer><span>{e(t['foot'])}</span><span>{e(t['rights'])}</span></footer></section>"""]
    for n, shot in enumerate(SHOTS, 1):
        img = images / f"shot-{n}-{lang}.png"
        if not img.is_file():
            sys.exit(f"missing image: {img}")
        head, cap = shot[lang]
        pages.append(f"""<section class="page"><div class="k">{n} / {len(SHOTS)}</div><h2>{e(head)}</h2>
<figure><img src="{img.resolve().as_uri()}" alt="{e(head)}"><figcaption>{e(cap)} <em>({e(t['synthetic'])})</em></figcaption></figure>
<footer><span>{e(t['foot'])}</span><span>{e(t['rights'])}</span></footer></section>""")
    # Same faces as the site (Latin and Latin Extended subsets), with absolute file URLs for the renderer.
    faces = re.findall(r"@font-face \{.*?\}", (ASSETS / "styles.css").read_text("utf-8"), re.S)
    css = "\n".join(faces).replace("url('fonts/", f"url('{(ASSETS / 'fonts').resolve().as_uri()}/") + CSS
    title = f"Amethis – {t['title'].lower()}"
    return (f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><title>{e(title)}</title>'
            f"<style>{css}</style></head><body>{''.join(pages)}</body></html>")


def main() -> None:
    images, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    assert len(SOURCES) == len(SHOTS)
    for lang in ("en", "pl"):
        (out / f"screens-{lang}.html").write_text(build(lang, images), "utf-8")
    print("ok", len(SHOTS), "shots")


if __name__ == "__main__":
    main()
