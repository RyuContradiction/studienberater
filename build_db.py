import chromadb
from sentence_transformers import SentenceTransformer
from finder import DB_PFAD, MODELL, SAMMLUNG, FLYER_SAMMLUNG
from loader import lade_alle_flyer, lade_alle_module

def baue(client, name, eintraege, modell):
    try:
        client.delete_collection(name)
    except Exception:
        pass
    eintraege = [m for m in eintraege if m.inhalt.strip()]
    if not eintraege:
        print(f"{name}: keine Inhalte")
        return
    sammlung = client.create_collection(name, metadata={"hnsw:space": "cosine"})
    texte = [f"{m.studiengang}. {m.titel}. {m.inhalt}" for m in eintraege]
    vektoren = modell.encode(texte, normalize_embeddings=True, show_progress_bar=True)
    sammlung.add(ids=[f"{name}-{i}" for i in range(len(eintraege))],
                 embeddings=vektoren.tolist(), documents=texte,
                 metadatas=[{"studiengang": m.studiengang, "titel": m.titel,
                             "inhalt": m.inhalt, "quelle": m.quelle} for m in eintraege])
    print(f"{name}: {len(eintraege)} Eintraege")

client = chromadb.PersistentClient(path=DB_PFAD)
modell = SentenceTransformer(MODELL)
baue(client, FLYER_SAMMLUNG, lade_alle_flyer(), modell)
baue(client, SAMMLUNG, lade_alle_module(), modell)
