"""Erzeugt einen vierseitigen Paper-Entwurf und ein DIN-A1-Poster aus lokalen Dateien."""
from pathlib import Path
import re
import textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
NAVY = '#102741'
BLUE = '#155a76'
TEAL = '#007f83'
DARK = '#213647'
LIGHT = '#edf5f5'
GREY = '#596b78'


def paper():
    src = (ROOT / 'mini-paper.md').read_text(encoding='utf-8')
    src = src.split('---', 2)[2].strip()
    src = re.sub(r'!\[[^\]]*\]\([^)]*\)\{[^}]*\}', '', src)
    pages = []
    fig = None
    ax = None
    y = 0

    def new_page():
        nonlocal fig, ax, y
        fig = plt.figure(figsize=(8.2677, 11.6929), facecolor='white')
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()
        pages.append(fig)
        y = 0.94

    def line(txt, size=9, weight='normal', color='#1f2c34', leading=0.015):
        nonlocal y
        if y < 0.065:
            new_page()
        ax.text(0.083, y, txt, fontsize=size, fontweight=weight, color=color,
                ha='left', va='top', transform=ax.transAxes)
        y -= leading

    new_page()
    line('HSD STUDY-FINDER:', 17, 'bold', NAVY, .029)
    line('RETRIEVAL-AUGMENTED GENERATION', 17, 'bold', NAVY, .028)
    line('Studienorientierung und unabhängige Ähnlichkeitswerte', 12, 'normal', TEAL, .026)
    line('Michael Adzase & Luan Jasari  ·  Advances in Intelligent Systems', 9, 'normal', GREY, .017)
    line('Entwurf  ·  5. Dezember 2026  ·  Proceedings-Template noch ausstehend', 8, 'normal', GREY, .029)
    for paragraph in re.split(r'\n\s*\n', src):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if paragraph.startswith('# '):
            y -= .012
            if y < .105:
                new_page()
            line(paragraph[2:].upper(), 10, 'bold', TEAL, .020)
            continue
        paragraph = re.sub(r'\*\*(.*?)\*\*', r'\1', paragraph)
        paragraph = re.sub(r'\*(.*?)\*', r'\1', paragraph)
        paragraph = paragraph.replace('`', '').replace('\n', ' ')
        for part in textwrap.wrap(paragraph, width=108, break_long_words=False, break_on_hyphens=False):
            line(part, 8.6, leading=.0144)
        y -= .008
    if len(pages) > 4:
        raise RuntimeError(f'Paper hat {len(pages)} Seiten und überschreitet das Limit.')
    with PdfPages(ROOT / 'mini-paper.pdf') as pdf:
        for i, fig in enumerate(pages, 1):
            fig.text(.91, .033, str(i), fontsize=8, color=GREY, ha='right')
            pdf.savefig(fig)
            plt.close(fig)
    print('Paper-Seiten:', len(pages))


def poster():
    fig = plt.figure(figsize=(23.3858, 33.1102), facecolor='#f6f9fa')
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    def rect(x, y, w, h, color, radius=.012, ec='none'):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0.008,rounding_size={radius}', linewidth=1, edgecolor=ec, facecolor=color))
    def txt(x, y, s, size=24, color=DARK, weight='normal', **kwargs):
        ax.text(x, y, s, fontsize=size, color=color, weight=weight, va='top', ha='left', **kwargs)
    def block(x, top, title, body, w=.42):
        txt(x, top, title.upper(), 26, TEAL, 'bold')
        txt(x, top-.022, textwrap.fill(body, 50, break_long_words=False, break_on_hyphens=False), 22, DARK, linespacing=1.42)
    rect(0, .865, 1, .14, NAVY, radius=0)
    txt(.055, .965, 'HSD STUDY-FINDER', 42, '#ffffff', 'bold')
    txt(.055, .923, 'Von Interessen zu Studienideen – mit Dokumenten und KI', 27, '#b8e4e0')
    txt(.055, .892, 'Michael Adzase & Luan Jasari  ·  Advances in Intelligent Systems', 18, '#e8f3f5')
    txt(.875, .892, 'ENTWURF', 17, '#e8f3f5', 'bold')

    block(.055, .835, 'Problem', 'Studieninteressierte müssen Interessen mit Angeboten vergleichen. Informationen sind auf Flyer und Modulhandbücher verteilt und oft schwer einzuordnen.')
    block(.535, .835, 'Idee', 'Ein lokaler Dialog nutzt passende Dokumentstellen, um Studienrichtungen zu erklären. Quellen und ein vorläufiges Ranking machen Teile des Ablaufs nachvollziehbar.')

    txt(.055, .675, 'SO FUNKTIONIERT DER PROTOTYP', 26, TEAL, 'bold')
    labels = [('01', 'DOKUMENTE', 'Flyer und\nModulhandbücher'), ('02', 'SUCHE', 'Embeddings und\nChromaDB'), ('03', 'ANTWORT', 'Lokales Sprachmodell\nQwen3:14b'), ('04', 'QUELLEN', 'Datei und Seite\nformal prüfen')]
    for i, (n, title, sub) in enumerate(labels):
        x = .055 + i*.233
        rect(x, .552, .202, .095, '#e3f0ef')
        txt(x+.015, .638, n, 18, TEAL, 'bold')
        txt(x+.015, .615, title, 19, NAVY, 'bold')
        txt(x+.015, .587, sub, 16, DARK, linespacing=1.3)
        if i < 3:
            ax.annotate('', xy=(x+.228, .600), xytext=(x+.207, .600), arrowprops={'arrowstyle':'-|>', 'color':TEAL, 'lw':2})

    block(.055, .515, 'Umsetzung', 'PDF-Texte werden mit Metadaten indexiert. Die semantische Suche liefert passende Ausschnitte; eine Bachelor- oder Masterauswahl kann Flyer eingrenzen. Ein getrenntes Vektorverfahren berechnet unabhängige Ähnlichkeitspunkte, keine Wahrscheinlichkeiten.')
    block(.535, .515, 'Erste Beobachtungen', '29 automatisierte Tests bestanden. In fünf selbst erstellten Suchbeispielen war der erwartete Flyer jeweils unter den ersten vier Treffern (5/5). Die Stichprobe ist nicht repräsentativ; die Belegtreue bleibt unbewertet.')

    rect(.055, .231, .89, .115, '#e1eff0')
    txt(.075, .326, 'EIN BEISPIEL', 23, TEAL, 'bold')
    txt(.075, .297, '„Ich mag Mathematik und möchte technische Produkte erfinden.“', 24, NAVY, 'bold')
    txt(.075, .268, 'Die Suche fand unter anderem den Bachelor-Flyer Maschinenbau – Produktentwicklung.', 20, DARK)

    block(.055, .205, 'Grenzen', 'PDF-Extraktion und Abschlusszuordnung sind unvollständig. Der formale Quellencheck prüft keine inhaltliche Richtigkeit. Zitate garantieren keine korrekten Schlussfolgerungen. Modellantworten können lange dauern.')
    block(.535, .205, 'Nächster Schritt', 'Fachlich annotierte Gespräche erstellen und Retrieval, Belegtreue, Verständlichkeit sowie Antwortdauer messen. Den schnellen Quellencheck und eine inhaltliche Prüfmethode vergleichen und im Praktikum diskutieren.')

    ax.plot([.055,.945], [.052,.052], color='#bfd1d6', lw=1.2)
    txt(.055, .044, 'KI-CON  ·  11. JANUAR 2027  ·  PROJEKT-DEMONSTRATION', 15, GREY, 'bold')
    txt(.055, .029, 'Repository: github.com/RyuContradiction/studienberater', 15, GREY)
    qr = plt.imread(ROOT / 'repository-qr.png')
    qr_ax = fig.add_axes([.88, .012, .075, .055]); qr_ax.imshow(qr); qr_ax.axis('off')
    fig.savefig(ROOT / 'poster-a1.pdf', format='pdf', facecolor=fig.get_facecolor())
    fig.savefig(ROOT / 'poster-a1.svg', format='svg', facecolor=fig.get_facecolor())
    plt.close(fig)

if __name__ == '__main__':
    paper()
    poster()
