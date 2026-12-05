"""Index der ausdrücklich zugeordneten Dateien aus datensammlung/Manuell bauen."""
import re
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from finder import DB_PFAD, MODELL, SAMMLUNG
from flyer import FLYER_SAMMLUNG, lade_flyer
from katalog import MANUELL, PROGRAMME


def speichern(client, modell, name, texte, metadaten):
    if not texte:
        raise ValueError(f"Keine Inhalte für {name}; bestehende Sammlung bleibt erhalten.")
    vektoren = modell.encode(texte, normalize_embeddings=True, show_progress_bar=True)
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)
    sammlung = client.create_collection(name, metadata={"hnsw:space": "cosine"})
    for start in range(0, len(texte), 1000):
        ende = min(start + 1000, len(texte))
        sammlung.add(ids=[f"{name}-{i}" for i in range(start, ende)],
                     embeddings=vektoren[start:ende].tolist(), documents=texte[start:ende],
                     metadatas=metadaten[start:ende])


def lese_manuell():
    flyer_texte, flyer_meta, handbuch_texte, handbuch_meta = [], [], [], []
    for key, program in PROGRAMME.items():
        for feld in ("flyer", "handbuch"):
            datei = program.get(feld)
            if datei and not (MANUELL / datei).is_file():
                raise FileNotFoundError(f"Dokument für {program['name']} fehlt: {datei}")
        for abschnitt in lade_flyer(MANUELL / program["flyer"]):
            flyer_texte.append(abschnitt.text)
            flyer_meta.append({"program_id": key, "studiengang": program["name"], "abschluss": "Bachelor", "typ": "flyer", "quelle": abschnitt.quelle, "seite": abschnitt.seite, "titel": abschnitt.abschnitt, "inhalt": abschnitt.text, "fachbereich": abschnitt.fachbereich, "abschnitt": abschnitt.abschnitt})
        if not program.get("handbuch"):
            continue
        for nummer, seite in enumerate(PdfReader(MANUELL / program["handbuch"]).pages, 1):
            text = re.sub(r"\s+", " ", seite.extract_text() or "").strip()
            if len(text) < 150 or nummer <= 2:
                continue
            # Abschnitte bleiben einer echten PDF-Seite zugeordnet; keine erfundenen Modultitel.
            for i in range(0, min(len(text), 4500), 900):
                teil = text[i:i + 1100].strip()
                if len(teil) < 150:
                    continue
                handbuch_texte.append(teil)
                handbuch_meta.append({"program_id": key, "studiengang": program["name"], "abschluss": "Bachelor", "typ": "handbuch", "quelle": program["handbuch"], "seite": nummer, "titel": f"Handbuchseite {nummer}", "inhalt": teil})
    return flyer_texte, flyer_meta, handbuch_texte, handbuch_meta


def main():
    ft, fm, ht, hm = lese_manuell()
    print(f"Manuelle Auswahl: {len(PROGRAMME)} Studiengänge, {len(ft)} Flyer- und {len(ht)} Handbuchabschnitte.")
    model = SentenceTransformer(MODELL)
    client = chromadb.PersistentClient(path=DB_PFAD)
    speichern(client, model, FLYER_SAMMLUNG, ft, fm)
    speichern(client, model, SAMMLUNG, ht, hm)
    print(f"Fertig: Daten in '{DB_PFAD}' gespeichert.")


if __name__ == "__main__":
    main()
