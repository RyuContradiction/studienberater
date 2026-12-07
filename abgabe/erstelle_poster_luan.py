"""Erstellt den DIN-A1-Posterentwurf zum Luan-Stand 187ecda (PDF, SVG, Vorschau)."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent
NAVY, TEAL, INK, SOFT, MUTED, WHITE = '#112942', '#007f83', '#203447', '#e7f2f1', '#536a78', '#ffffff'
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['svg.fonttype'] = 'none'
fig = plt.figure(figsize=(33.1102, 23.3858), facecolor='#f6f9fa')
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

def box(x, y, w, h, color=WHITE, radius=.010, border='none'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0.006,rounding_size={radius}', facecolor=color, edgecolor=border, linewidth=1))
def txt(x, y, text, size=21, color=INK, weight='normal', **kwargs):
    ax.text(x, y, text, fontsize=size, color=color, weight=weight, va='top', ha='left', linespacing=1.35, **kwargs)
def section(x, y, number, title):
    txt(x, y, number, 18, TEAL, 'bold')
    txt(x+.032, y+.003, title, 26, NAVY, 'bold')
    ax.plot([x, x+.278], [y-.035, y-.035], color='#bfdbd9', lw=2)

# Titel und QR: zugeschnitten auf ein einzelnes DIN-A1-Querformat.
ax.add_patch(plt.Rectangle((0, .835), 1, .165, color=NAVY))
txt(.035, .978, 'KI-CON 2027  ·  ADVANCES IN INTELLIGENT SYSTEMS', 16, '#a8dcd8', 'bold')
txt(.035, .936, 'HSD STUDY-FINDER 2.0', 42, WHITE, 'bold')
txt(.035, .877, 'Adaptiver Studiengangs-Akinator mit semantischen Modul-Embeddings', 24, '#d6f1ef')
txt(.035, .846, 'Luan Jasari & Michael Adzase  ·  Hochschule Düsseldorf', 17, '#e1eeee')
qr = plt.imread(str(OUT / 'repository-qr.png'))
qrax = fig.add_axes([.897, .854, .077, .103]); qrax.imshow(qr, interpolation='nearest'); qrax.axis('off')
txt(.887, .976, 'PROJEKT-REPOSITORY', 12, '#a8dcd8', 'bold')

# Drei Spalten mit großzügigem Abstand.
for x in (.035, .355, .675): box(x-.008, .076, .294, .726)
section(.043, .780, '01', 'PROBLEM & ZIEL')
txt(.043, .725, 'Studieninteressierte müssen eigene, oft\nunklare Interessen mit umfangreichen\nModulhandbüchern abgleichen.', 21)
txt(.043, .630, 'HERAUSFORDERUNGEN', 15, TEAL, 'bold')
txt(.043, .600, '•  Fachsprache und ähnliche Grundlagen\n   erschweren den Vergleich.\n\n•  Freitext kann Wünsche und Abneigungen\n   ausdrücken – auch indirekt.\n\n•  Ein generiertes Ergebnis allein erklärt\n   nicht, wie eine Empfehlung entsteht.', 19)
box(.044, .318, .259, .114, SOFT)
txt(.057, .418, 'FORSCHUNGSFRAGE', 15, TEAL, 'bold')
txt(.057, .386, 'Wie lassen sich Interessen schrittweise\nmit Studieninhalten vergleichen und\nals Ranking nachvollziehbar darstellen?', 19, NAVY, 'bold')
txt(.043, .270, 'FOKUS DES POSTERS', 15, TEAL, 'bold')
txt(.043, .239, 'Medieninformatik · Medientechnik\nTon und Bild · Data Science & AI', 19)
txt(.043, .167, 'Der aktuelle Loader verarbeitet auch\nweitere passende Dokumentdateien.', 16, MUTED)

section(.363, .780, '02', 'SO FUNKTIONIERT ES')
steps = [
 ('1', 'DOKUMENTE', 'PDF-Texte bereinigen; Modultexte\nund Flyer getrennt indexieren.'),
 ('2', 'EMBEDDINGS', 'Mehrsprachiges MiniLM bildet Texte\nals Vektoren ab; ChromaDB speichert sie.'),
 ('3', 'DIALOG', 'Ollama formuliert Folgefragen aus\nVerlauf und abgerufenen Auszügen.'),
 ('4', 'RANKING', 'Antwortsignale bilden ein Profil;\nKosinusähnlichkeit sortiert Studiengänge.')]
for i,(num,title,body) in enumerate(steps):
    y=.721-i*.106
    box(.363,y-.081,.259,.091, '#edf6f5')
    txt(.374,y-.004,num,24,TEAL,'bold')
    txt(.402,y-.003,title,15,NAVY,'bold')
    txt(.402,y-.030,body,16)
txt(.363, .256, 'RETRIEVAL IM AKTUELLEN CODE', 15, TEAL, 'bold')
txt(.363, .224, 'Zuerst Modulhandbücher, bei fehlendem\npassenden Treffer ersatzweise Flyer.\nDie zwei führenden Kandidaten lenken\ndie Suche und die nächste Frage.', 18)
txt(.363, .126, 'LLM-Frage und Ranking sind getrennte Schritte.', 15, MUTED)

section(.683, .780, '03', 'PROFIL & ERGEBNIS')
txt(.683, .727, 'ZENTRIERUNG DER MODULVEKTOREN', 15, TEAL, 'bold')
box(.684, .642, .258, .055, SOFT)
txt(.698, .682, 'v′ = norm(v − μ)', 24, NAVY, 'bold')
txt(.683, .618, 'μ ist der Mittelwert aller Modulvektoren.\nDas soll allgemeine Anteile reduzieren; die\nWirkung wurde noch nicht verglichen.', 18)
txt(.683, .518, 'POSITIVES UND NEGATIVES FEEDBACK', 15, TEAL, 'bold')
box(.684, .429, .258, .060, SOFT)
txt(.698, .473, 'p = norm(μ⁺ − 0,5 · μ⁻)', 23, NAVY, 'bold')
txt(.683, .404, 'Antworten bilden ein Interessenprofil.\nNegation wird regelbasiert erkannt;\nFehlinterpretationen sind möglich.', 18)
txt(.683, .307, 'STATUS & NÄCHSTE SCHRITTE', 15, TEAL, 'bold')
txt(.683, .276, '•  Prototyp: offene und fünfstufige Antworten\n•  Ähnlichkeitswerte ≠ Eignungswahrscheinlichkeit\n•  2 Tests bestanden; 3 Tests veraltet / fehlgeschlagen\n•  Offen: Vergleich ohne Zentrierung,\n   fachliche Bewertung und Nutzendenstudie', 17)

# Fußzeile: Fokus auf Quellen und Versionsstand.
ax.plot([.035,.965],[.057,.057],color='#bcd3d2',lw=1.5)
txt(.035, .046, 'CODESTAND: LUAN · 187ecda   |   ENTWURF · 06.12.2026   |   Studienorientierung, keine Eignungsdiagnose', 12, MUTED)
txt(.575, .046, 'Reimers & Gurevych (2019): Sentence-BERT  ·  Lewis et al. (2020): RAG', 12, MUTED)
fig.savefig(OUT / 'poster-luan-a1.pdf', facecolor=fig.get_facecolor())
fig.savefig(OUT / 'poster-luan-a1.svg', facecolor=fig.get_facecolor())
fig.savefig(OUT / 'poster-luan-vorschau.png', dpi=80, facecolor=fig.get_facecolor())
plt.close(fig)
print('Poster erstellt: PDF, SVG und PNG')
