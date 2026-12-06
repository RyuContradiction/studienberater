import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader

DATEN_ORDNER = Path(__file__).parent / "data"
FLYER_ORDNER = Path(__file__).parent / "datensammlung" / "flyer"
def normalisiere_studiengang(datei):
    return re.sub(r"_(?:Modulhandbuch|Flyer)(?:_.*)?$", "", Path(datei).stem).strip()

WERBUNG = re.compile(r"\b(?:welt verändern|zukunft gestalten|teil von systemen sein|spannende perspektiven|vielfältige karrierechancen|zukunftsweisend|traumjob)\b", re.I)

MODUL_KOPF = re.compile(r"\b(?:[A-Z]{1,4}\s?\d{1,2}(?:\.\d{1,2})?\s*[:–-]|Modul\s+\d{1,2}(?:\.\d{1,2})?\s*:|PF\s?\d\.\d{1,2})\s+(?P<titel>.{3,100})$")
UNWICHTIG = re.compile(r"\b(?:Bachelorarbeit|Abschlussarbeit|Abschlusssemester|Externes Semester|Praxis(?:semester|phase)?)\b", re.I)

@dataclass
class Modul:
    studiengang: str
    titel: str
    inhalt: str
    quelle: str = "Modulhandbuch"

def _seiten(pfad):
    pages = [[z.strip() for z in (p.extract_text() or "").splitlines() if z.strip()] for p in PdfReader(pfad).pages]
    rand = Counter(z.lower() for s in pages for z in s[:3] + s[-3:])
    limit = max(2, (len(pages) + 1) // 2)
    wiederholt = {z for z, n in rand.items() if n >= limit} | {str(n) for n in range(1, len(pages) + 1)}
    return [[z for z in s if z.lower() not in wiederholt] for s in pages]

def lade_pdf(pfad):
    texte, aktuell = {}, None
    for seite in _seiten(pfad):
        for zeile in seite[:10]:
            if re.search(r"\.{4,}", zeile):
                continue
            treffer = MODUL_KOPF.search(zeile)
            if treffer:
                aktuell = treffer["titel"].split(": ")[-1].strip()
                break
        if aktuell:
            texte[aktuell] = texte.get(aktuell, "") + "\n" + "\n".join(seite)
    module = []
    for titel, text in texte.items():
        if UNWICHTIG.search(titel):
            continue
        muster = re.compile(r"^(?:\d\s+)?(?:Lehrinhalte|Inhalte)\W*(?P<text>.{30,}?)(?=Literatur|Lehr\s?und\s?Lernformen|Lehrformen|Prüfungsform|\Z)", re.S | re.M)
        ziele = re.compile(r"^(?:\d\s+)?(?:Lernergebnisse|Lernziele)\W*(?P<text>.{30,}?)(?=Literatur|Lehr\s?und\s?Lernformen|Lehrformen|Prüfungsform|\Z)", re.S | re.M)
        found = muster.search(text) or ziele.search(text)
        inhalt = re.sub(r"\s+", " ", found["text"]).strip() if found else ""
        inhalt = re.sub(r"(\w)- (?=[a-zäöüß])", r"\1", inhalt)
        if len(inhalt) < 30:
            continue
        studiengang = normalisiere_studiengang(pfad.name)
        if studiengang:
            module.append(Modul(studiengang, titel, inhalt[:500]))
    return module

def lade_alle_module():
    return [m for p in sorted(DATEN_ORDNER.glob("*_Modulhandbuch*.pdf")) for m in lade_pdf(p)]

def lade_alle_flyer():
    flyer = []
    for pfad in sorted(FLYER_ORDNER.glob("*_Flyer*.pdf")):
        if "infoblatt" in pfad.stem.lower():
            continue
        name = normalisiere_studiengang(pfad.name)
        if not name:
            continue
        seiten = _seiten(pfad)
        text = re.sub(r"\s+", " ", " ".join(z for s in seiten for z in s)).strip()
        saetze = re.split(r"(?<=[.!?])\s+", text)
        text = " ".join(z for z in saetze if len(z) >= 25 and not WERBUNG.search(z))
        if len(text) < 30:
            continue
        start = 0
        while start < len(text):
            ende = min(start + 500, len(text))
            if ende < len(text) and " " in text[start:ende]:
                ende = text.rfind(" ", start, ende)
            teil = text[start:ende].strip()
            if len(teil) >= 30:
                flyer.append(Modul(name, name, teil, "Flyer"))
            if ende >= len(text):
                break
            start = max(start + 1, ende - 60)
    return flyer
