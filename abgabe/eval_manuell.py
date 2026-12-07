"""Explorative Prüfung der aktuellen manuellen Flyerauswahl; keine Goldstandard-Evaluation."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import chromadb
from sentence_transformers import SentenceTransformer
from finder import DB_PFAD, MODELL
from flyer import FLYER_SAMMLUNG, flyer_kontext
from katalog import PROGRAMME

FAELLE = [
    ("aia", "Ich möchte Gebäude entwerfen und mich mit Innenräumen beschäftigen."),
    ("bba", "Ich möchte Betriebswirtschaft und die Führung von Unternehmen kennenlernen."),
    ("bmi", "Ich möchte Software für digitale Medien programmieren und gestalten."),
    ("bmt", "Mich interessieren die technischen Grundlagen von Bild, Ton und Medienproduktion."),
    ("btub", "Ich interessiere mich für die Verbindung von Musik, Tontechnik und Bildproduktion."),
    ("daisy", "Ich möchte Daten auswerten und künstliche Intelligenz anwenden."),
    ("beit", "Ich interessiere mich für elektrische Schaltungen und Automatisierung."),
]


def main():
    sammlung = chromadb.PersistentClient(path=DB_PFAD).get_collection(FLYER_SAMMLUNG)
    modell = SentenceTransformer(MODELL)
    ergebnisse = []
    for key, frage in FAELLE:
        kontext = flyer_kontext(sammlung, modell.encode, [{"role": "user", "content": frage}], limit=3,
                               abschluss="Bachelor", erlaubte_programme={p["name"] for p in PROGRAMME.values()})
        import re
        quellen = list(dict.fromkeys(re.findall(r"\[([^,\]]+\.pdf), Seite", kontext)))
        erwartet = PROGRAMME[key]["flyer"]
        ergebnisse.append({"frage": frage, "erwartet": erwartet, "quellen": quellen, "treffer": erwartet in quellen})
    daten = {"hinweis": "Selbst formulierte, nicht unabhängig annotierte Einzelfälle; keine repräsentative Qualitätsmessung.",
             "datenbank": FLYER_SAMMLUNG, "limit_verschiedene_flyer": 3,
             "ergebnisse": ergebnisse, "treffer": sum(x["treffer"] for x in ergebnisse), "anzahl": len(ergebnisse)}
    ziel = Path(__file__).with_name("eval-manuell.json")
    ziel.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(daten, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
