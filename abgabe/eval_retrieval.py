"""Kleine explorative Retrieval-Prüfung; keine repräsentative Wirksamkeitsstudie.

Ausführen: HF_HUB_OFFLINE=1 .venv/bin/python abgabe/eval_retrieval.py
Erfordert die zuvor mit build_db.py erstellte lokale Datenbank und das Embedding-Modell.
"""
from pathlib import Path
import json
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import chromadb
from sentence_transformers import SentenceTransformer
from finder import MODELL, DB_PFAD
from flyer import FLYER_SAMMLUNG, flyer_kontext

FAELLE = [
    {"id":"produktentwicklung", "frage":"Ich mag Mathematik und möchte technische Produkte selbst entwickeln und erfinden.", "erwartet":"HSD_Studiengangflyer_bpe.pdf"},
    {"id":"elektrotechnik", "frage":"Mich interessieren elektrische Schaltungen, Sensoren und Elektronik.", "erwartet":"HSD_Studiengangflyer_beit.pdf"},
    {"id":"medieninformatik", "frage":"Ich möchte Software programmieren und digitale Medien gestalten.", "erwartet":"HSD_Studiengangflyer_bmi.pdf"},
    {"id":"kindheit", "frage":"Ich möchte mit Kindern und Familien arbeiten und mich mit Erziehung beschäftigen.", "erwartet":"HSD_Studiengangflyer_bapkf.pdf"},
    {"id":"umwelt", "frage":"Mich interessieren Klimaschutz und nachhaltige technische Verfahren.", "erwartet":"HSD_Studiengangflyer_buvt.pdf"},
]


def main():
    modell = SentenceTransformer(MODELL)
    sammlung = chromadb.PersistentClient(path=DB_PFAD).get_collection(FLYER_SAMMLUNG)
    zeilen = []
    for fall in FAELLE:
        kontext = flyer_kontext(sammlung, modell.encode, [{"role":"user", "content":fall["frage"]}], limit=4, abschluss="Bachelor")
        quellen = list(dict.fromkeys(re.findall(r"\[([^,\]]+\.pdf), Seite", kontext)))
        zeilen.append({**fall, "quellen":quellen, "treffer":fall["erwartet"] in quellen})
    daten = {"hinweis":"Explorative, von der Projektseite erstellte Fälle. Erwartete Dokumente sind keine fachlich vollständig annotierte Goldmenge; nicht repräsentativ.", "abschluss":"Bachelor", "limit_dokumente":4, "faelle":zeilen, "treffer":sum(x["treffer"] for x in zeilen), "anzahl":len(zeilen)}
    ziel = Path(__file__).with_name("eval-retrieval.json")
    ziel.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(daten, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
