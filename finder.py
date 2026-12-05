from pathlib import Path
import os
import re
import chromadb
import numpy as np
from themen import DETAILS, FRAGE_TEXTE, THEMEN, OFFENE_FRAGEN

MODELL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DB_PFAD = str(Path(__file__).resolve().parent / ".chroma_db")
SAMMLUNG = "hsd_manuell_handbuch_v1"
ANTWORTEN = {"Ja": 1.0, "Eher ja": 0.5, "Weiß nicht": 0.0, "Eher nein": -0.5, "Nein": -1.0}
MIN_FRAGEN, MAX_FRAGEN, BETA, GAMMA = 8, 12, 1.0, 0.5
TRENNER = re.compile(r"[,.;!?\n]|\baber\b|\bund\b|\bsondern\b|\boder\b", re.I)
VERNEINUNG = re.compile(r"\b(?:kein\w*|nicht|nie|nichts|hasse\w*|ungern|langweilig\w*)\b", re.I)


def normiere(v):
    return v / (np.linalg.norm(v) or 1.0)


def ohne_codes(text):
    text = re.sub(r"\s*\((?:[A-Z]{1,4}\s*)?\d+(?:\.\d+)*\)", "", text)
    text = re.sub(r"\b(?:[A-Z]{1,4}\s*)?\d+(?:\.\d+)+\s*[:–-]\s*", "", text)
    text = re.sub(r"\b(?:[A-Z]{1,4}\s*\d{1,3}|Modul\s+\d+(?:\.\d+)*)\s*[:–-]\s*", "", text)
    return re.sub(r"^(?:Vertiefung|Fokusmodul)\s+", "", text, flags=re.I).strip()


class Finder:
    def __init__(self, vectors, modules, embed):
        raw = np.asarray(vectors, dtype=float)
        self.middle = raw.mean(axis=0)
        self.V = np.array([normiere(v - self.middle) for v in raw])
        self.modules, self.embed = modules, embed
        self.programs = sorted({m["studiengang"] for m in modules})
        # Pro Dokumenttyp gleich gewichten, damit lange Handbücher Flyer nicht verdrängen.
        self.centroids = {}
        for p in self.programs:
            ids = self.indices(p)
            typen = {self.modules[i].get("typ", "handbuch") for i in ids}
            mittel = [normiere(self.V[[i for i in ids if self.modules[i].get("typ", "handbuch") == typ]].mean(axis=0)) for typ in typen]
            self.centroids[p] = normiere(np.mean(mittel, axis=0))
        self.T = None
        self.D = None

    def _ensure_topics(self):
        """Die frühere Themenlogik wird nur für alte Antwortformate benötigt."""
        if self.T is not None:
            return
        self.T = {t: self.embed_text(f"{t}: {d}") for t, d in THEMEN.items()}
        self.D = {f"{t}|{i}": self.embed_text(f"{t}: {d}") for t, values in DETAILS.items() for i, d in enumerate(values)}
        self.topic_by_module = [max(self.T, key=lambda t: self.V[i] @ self.T[t]) for i in range(len(self.modules))]
        self.broad_topics = sorted(THEMEN, key=lambda t: (t in {"Mathematik", "Cybersecurity"}, self.breadth(t)), reverse=True)

    @classmethod
    def aus_datenbank(cls):
        from sentence_transformers import SentenceTransformer
        from flyer import FLYER_SAMMLUNG
        client = chromadb.PersistentClient(path=DB_PFAD)
        data = [client.get_collection(name).get(include=["embeddings", "metadatas"]) for name in (SAMMLUNG, FLYER_SAMMLUNG)]
        vectors = np.concatenate([np.asarray(d["embeddings"]) for d in data])
        modules = [m for d in data for m in d["metadatas"]]
        return cls(vectors, modules, SentenceTransformer(MODELL).encode)

    def indices(self, program):
        return [i for i, m in enumerate(self.modules) if m["studiengang"] == program]

    def embed_text(self, text):
        return normiere(np.asarray(self.embed(text), dtype=float) - self.middle)

    def breadth(self, topic):
        return sum(np.max(self.V[self.indices(p)] @ self.T[topic]) >= 0.42 for p in self.programs), sum(t == topic for t in self.topic_by_module)

    def signale(self, answers):
        """Die tatsächlich für das Profil verwendeten Textteile und Gewichte."""
        signals = []
        for key, answer in answers.items():
            if isinstance(answer, str):
                for part in TRENNER.split(answer):
                    if (len(part.strip()) < 3 and part.strip().casefold() != "ki") or part.strip().lower() in {"nein", "keine", "nichts", "okay", "doch"} or re.search(r"\b(?:weiß nicht|keine ahnung|unsicher|kompatibilit\w*|ergebnisse|optionen|beratung|fertig|passt zu mir)\b", part, re.I):
                        continue
                    # "nicht nur" drückt oft eine Ergänzung aus, keine Abneigung.
                    negative = bool(VERNEINUNG.search(re.sub(r"\bnicht\s+nur\b", "", part, flags=re.I))) or key == "offen|abneigung"
                    bereinigt = VERNEINUNG.sub("", part).strip()
                    if bereinigt:
                        # "Erfinden" ist ohne Kontext vage. Für die Orientierung wird
                        # digitale Entwicklung als mögliche (nicht sichere) Deutung ergänzt.
                        if not negative and re.search(r"\berfind\w*", bereinigt, re.I) and not re.search(r"\b(?:medizin\w*|medikament\w*|chemie|kunst\w*|mode|essen|kochen|musik\w*)\b", bereinigt, re.I):
                            bereinigt += ". Mögliche Richtung: neue digitale Lösungen, Software und intelligente technische Systeme entwickeln."
                        signals.append((part.strip(), self.embed_text(bereinigt), -1.0 if negative else 1.0))
            else:
                if isinstance(key, str) and key.startswith(("thema|", "detail|")):
                    self._ensure_topics()
                vector = self.T[key[6:]] if isinstance(key, str) and key.startswith("thema|") else self.D[key[7:]] if isinstance(key, str) and key.startswith("detail|") else self.V[int(key)]
                signals.append((str(key), vector, answer))
        return signals

    def profil_beitraege(self, answers):
        signals = self.signale(answers)
        n_pos = sum(w > 0 for _, _, w in signals)
        n_neg = sum(w < 0 for _, _, w in signals)
        return [(text, v * (BETA * w / n_pos if w > 0 else GAMMA * w / n_neg))
                for text, v, w in signals if w != 0]

    def profile(self, answers, beitraege=None):
        parts = self.profil_beitraege(answers) if beitraege is None else beitraege
        return normiere(sum((v for _, v in parts), np.zeros(self.V.shape[1])))

    def erklaerung_ranking(self, program, answers, beitraege=None):
        """Exakte additive Beiträge zum Rohwert nach Profilnormalisierung."""
        parts = self.profil_beitraege(answers) if beitraege is None else beitraege
        total = sum((v for _, v in parts), np.zeros(self.V.shape[1]))
        length = np.linalg.norm(total)
        if not length:
            return []
        return [(text, float(50 * vector @ self.centroids[program] / length)) for text, vector in parts]

    def ranking(self, profile):
        if not np.linalg.norm(profile):
            return [(p, 0.0) for p in self.programs]
        return sorted(((p, float(np.clip(50 + 50 * profile @ self.centroids[p], 0, 100))) for p in self.programs), key=lambda x: x[1], reverse=True)

    def next_question(self, profile, answers):
        if "interessen" not in answers:
            return "interessen", "Wofür interessierst du dich in deiner Freizeit oder im Bereich Technik, Medien und Gestaltung?", "text", ""
        self._ensure_topics()
        topics = {k[6:]: v for k, v in answers.items() if isinstance(k, str) and k.startswith("thema|")}
        asked_open = {k[6:] for k in answers if isinstance(k, str) and k.startswith("offen|")}
        open_topics = [t for t in self.broad_topics if t not in topics]
        closed = sum(not isinstance(k, str) or k.startswith(("thema|", "detail|")) for k in answers)
        if len(topics) >= 4 and closed // 3 > len(asked_open):
            name = next((n for n in OFFENE_FRAGEN if n not in asked_open), None)
            if name:
                return f"offen|{name}", OFFENE_FRAGEN[name], "text", ""
        if open_topics and (len(topics) < 4 or (closed % 3 == 0 and open_topics)):
            topic = open_topics[0]
            return f"thema|{topic}", f"Interessierst du dich dafür, {FRAGE_TEXTE[topic]}?", "buttons", ""
        for topic, value in sorted(topics.items(), key=lambda x: x[1], reverse=True):
            if value <= 0:
                continue
            for i, detail in enumerate(DETAILS[topic]):
                key = f"detail|{topic}|{i}"
                if key not in answers:
                    return key, f"Interessierst du dich dafür, {detail}?", "buttons", ""
        if open_topics:
            topic = open_topics[0]
            return f"thema|{topic}", f"Interessierst du dich dafür, {FRAGE_TEXTE[topic]}?", "buttons", ""
        return None, "", "", ""

    def ist_fertig(self, profile, answers):
        rank = self.ranking(profile)
        clear = len(rank) > 1 and rank[0][1] >= 72 and rank[0][1] - rank[1][1] >= 15
        return len(answers) >= MAX_FRAGEN or (len(answers) >= MIN_FRAGEN and clear)

    def gruende(self, program, answers):
        topics = [k[6:] for k, v in answers.items() if isinstance(k, str) and k.startswith("thema|") and v > 0]
        topics += [DETAILS[k.split("|")[1]][int(k.rsplit("|", 1)[1])] for k, v in answers.items() if isinstance(k, str) and k.startswith("detail|") and v > 0]
        modules = [ohne_codes(self.modules[i]["titel"]) for i, v in answers.items() if isinstance(i, int) and v > 0 and self.modules[i]["studiengang"] == program]
        return topics + modules

    def bestes_modul(self, program, profile):
        ids = self.indices(program)
        handbuch = [i for i in ids if self.modules[i].get("typ") == "handbuch"]
        ids = handbuch or ids
        return self.modules[max(ids, key=lambda i: self.V[i] @ profile)] if ids else None


def erklaere(modul):
    try:
        from langchain_ollama import ChatOllama
        from langchain_core.messages import HumanMessage, SystemMessage
        system = "Erkläre den Handbuchinhalt in einem einfachen deutschen Satz mit höchstens 18 Wörtern. Keine Modulcodes und kein Fachjargon."
        user = f"{ohne_codes(modul['titel'])}: {ohne_codes(modul['inhalt'][:300])}"
        return ohne_codes(ChatOllama(model=os.getenv("STUDIENBERATER_MODELL", "qwen3:14b"), temperature=0.2, reasoning=False).invoke([SystemMessage(content=system), HumanMessage(content=user)]).content.strip())
    except Exception:
        return ""
