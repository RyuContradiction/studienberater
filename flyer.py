"""Flyer mit Quellen, Studiengang und Abschnitten für die Beratung erschließen."""
from dataclasses import dataclass
from pathlib import Path
import random
import re

from pypdf import PdfReader
from beratung import hat_anhaltspunkt

FLYER_ORDNER = Path(__file__).parent / "datensammlung" / "flyer"
FLYER_SAMMLUNG = "hsd_manuell_flyer_v1"
KOPF = re.compile(r"\b(Bachelor|Master)\s+of\s+(?:Arts|Science|Engineering)\b", re.I)
RUBRIK = re.compile(r"(?im)^\s*(Profil|Berufsfelder|Berufliche Perspektiven|Studienverlauf|Studieninhalte|Zugangsvoraussetzungen|Persönliche Interessen und Fähigkeiten)\s*:?[ \t]*$")


@dataclass
class FlyerAbschnitt:
    quelle: str
    seite: int
    text: str
    studiengang: str = "Unbekannt"
    abschluss: str = "Unbekannt"
    fachbereich: str = "Unbekannt"
    abschnitt: str = "Allgemein"


def _bereinigen(text):
    text = re.sub(r"(\w)-\s*\n\s*(?=[a-zäöüß])", r"\1", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def metadaten_aus_kopf(text):
    """Nur Angaben aus dem Titelbereich verwenden; fehlende Werte bleiben unbekannt."""
    text = _bereinigen(text)
    titelbereich = text.split("Hochschule Düsseldorf", 1)[0]
    match = KOPF.search(titelbereich)
    if not match:
        return "Unbekannt", "Unbekannt", "Unbekannt"
    abschluss = match.group(1).capitalize()
    name = re.sub(r"\s+", " ", titelbereich[match.end():]).strip(" –-\n")
    fach = re.search(r"(?im)^\s*Fachbereich\s+([^\n]+(?:\n(?:und|Verfahrenstechnik|Informationstechnik)[^\n]*)?)", text)
    fachbereich = re.sub(r"\s+", " ", fach.group(1)).strip() if fach else "Unbekannt"
    return name or "Unbekannt", abschluss, fachbereich


def lade_flyer(pfad):
    seiten = [_bereinigen(seite.extract_text() or "") for seite in PdfReader(pfad).pages]
    name, abschluss, fachbereich = metadaten_aus_kopf(seiten[0] if seiten else "")
    abschnitte = []
    aktuelle_rubrik = "Allgemein"
    for nummer, text in enumerate(seiten, 1):
        treffer = list(RUBRIK.finditer(text))
        start = 0
        for match in treffer + [None]:
            ende = match.start() if match else len(text)
            teil = re.sub(r"\s+", " ", text[start:ende]).strip()
            for i in range(0, len(teil), 700):
                stueck = teil[i:i + 900].strip()
                if len(stueck) >= 100:
                    abschnitte.append(FlyerAbschnitt(pfad.name, nummer, stueck, name, abschluss, fachbereich, aktuelle_rubrik))
            if match:
                aktuelle_rubrik = match.group(1).strip().capitalize()
                start = match.end()
    return abschnitte


def lade_alle_flyer(ordner=FLYER_ORDNER):
    return [abschnitt for pfad in sorted(ordner.glob("*.pdf")) for abschnitt in lade_flyer(pfad)]


def flyer_kontext(sammlung, embed, verlauf, limit=5, abschluss="Noch offen", erlaubte_programme=None, bevorzugte_programme=None):
    """Semantische Treffer mit Abschlussfilter und unterschiedlichen Studiengängen."""
    count = sammlung.count()
    if not count:
        return ""
    antworten = [m["content"] for m in verlauf if m["role"] == "user" and hat_anhaltspunkt(m["content"])]
    if antworten:
        suche = " ".join(antworten[-4:])
        if re.search(r"produkt|erfind", suche, re.I) and re.search(r"entwickel|erfind|konstru", suche, re.I):
            suche += " Produktentwicklung Konstruktion Entwurf"
        # Bei kurzen Eingaben überlagern allgemeine Zusatzwörter das eigentliche Interesse nicht.
        ergebnis = sammlung.query(query_embeddings=[list(map(float, embed(suche)))],
                                 n_results=count, include=["documents", "metadatas"])
        paare = list(zip(ergebnis["documents"][0], ergebnis["metadatas"][0]))
    else:
        daten = sammlung.get(include=["documents", "metadatas"])
        paare = list(zip(daten["documents"], daten["metadatas"]))
        random.shuffle(paare)
    if erlaubte_programme is not None:
        paare = [(text, m) for text, m in paare if m.get("studiengang") in erlaubte_programme]
    if abschluss in ("Bachelor", "Master"):
        paare = [(text, m) for text, m in paare if m.get("abschluss") == abschluss]
    elif antworten and not re.search(r"\bmaster\b", " ".join(antworten), re.I):
        # Der Abschluss ist offen: Bachelor unter den relevanten Treffern zuerst,
        # Master bleiben möglich und werden nicht als ungeeignet bewertet.
        relevante, uebrige = paare[:max(40, limit * 8)], paare[max(40, limit * 8):]
        paare = sorted(relevante, key=lambda p: p[1].get("abschluss") != "Bachelor") + uebrige
    if bevorzugte_programme:
        position = {name: i for i, name in enumerate(bevorzugte_programme)}
        paare = sorted(paare, key=lambda p: position.get(p[1].get("studiengang"), len(position)))
    ausgewaehlt, quellen = [], []
    for text, meta in paare:
        if meta["quelle"] not in quellen:
            ausgewaehlt.append((text, meta))
            quellen.append(meta["quelle"])
        if len(quellen) >= limit:
            break
    for quelle in quellen:
        for rubrik in ("Profil",):
            zusatz = next(((text, meta) for text, meta in paare
                           if meta["quelle"] == quelle and (text, meta) not in ausgewaehlt
                           and (meta.get("abschnitt", "").lower() == rubrik.lower()
                                or rubrik.lower() in text.lower())), None)
            if zusatz:
                ausgewaehlt.append(zusatz)
    return "\n\n".join(f"[{m['quelle']}, Seite {m['seite']} | {m.get('studiengang', 'Unbekannt')} | {m.get('abschluss', 'Unbekannt')} | Fachbereich {m.get('fachbereich', 'Unbekannt')} | {m.get('abschnitt', 'Allgemein')}] {t}" for t, m in ausgewaehlt)


def passende_modulprogramme(sammlung, module, abschluss):
    """Nur exakte Namensübereinstimmungen als verifizierte Abschlusszuordnung nutzen."""
    def normalisiere(name):
        name = re.sub(r"\s*\((?:B|M)\.(?:Sc|Eng|A)\.\)", "", name, flags=re.I)
        return re.sub(r"[^\w]", "", name, flags=re.UNICODE).casefold()
    metadaten = sammlung.get(include=["metadatas"])["metadatas"]
    namen = {normalisiere(m.get("studiengang", "")) for m in metadaten if m.get("abschluss") == abschluss}
    namen.discard("")
    namen.discard(normalisiere("Unbekannt"))
    return {m["studiengang"] for m in module if normalisiere(m["studiengang"]) in namen}
