from pathlib import Path
import difflib
import json
import os
import re
import numpy as np
import chromadb
from themen import STARTFRAGE

MODELL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DB_PFAD = str(Path(__file__).resolve().parent / ".chroma_db")
SAMMLUNG, FLYER_SAMMLUNG = "hsd_module", "hsd_flyer"
ANTWORTEN = {"Ja": 1.0, "Eher ja": 0.5, "Weiß nicht": 0.0, "Eher nein": -0.5, "Nein": -1.0}
MIN_FRAGEN, MAX_FRAGEN, BETA, GAMMA = 5, 14, 1.0, 0.5
OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:latest")
OLLAMA_TIMEOUT = 90
TRENNER = re.compile(r"[,.;!?\n]|\baber\b|\bund\b|\bsondern\b|\boder\b", re.I)
VERNEINUNG = re.compile(r"\b(?:kein\w*|nicht|nie|nichts|hasse\w*|ungern|langweilig\w*)\b", re.I)
DISTANZ_GRENZE = 0.68
WERBESPRACHE = re.compile(r"\b(?:welt verändern|zukunft gestalten|teil von system\w*|systeme? verändern|bahnbrechend|revolutionär|etwas bewegen)\b", re.I)

def normiere(v):
    return v / (np.linalg.norm(v) or 1.0)

def ohne_codes(text):
    text = re.sub(r"\s*\((?:[A-Z]{1,4}\s*)?\d+(?:\.\d+)*\)", "", text)
    text = re.sub(r"\b(?:[A-Z]{1,4}\s*)?\d+(?:\.\d+)+\s*[:–-]\s*", "", text)
    text = re.sub(r"\b(?:[A-Z]{1,4}\s*\d{1,3}|Modul\s+\d+(?:\.\d+)*)\s*[:–-]\s*", "", text)
    return re.sub(r"^(?:Vertiefung|Fokusmodul)\s+", "", text, flags=re.I).strip()

class Finder:
    def __init__(self, vectors, modules, embed, flyer_store=None, module_store=None):
        raw = np.asarray(vectors, dtype=float)
        self.middle = raw.mean(axis=0)
        self.V = np.array([normiere(v - self.middle) for v in raw])
        self.modules, self.embed = modules, embed
        self.flyer_store, self.module_store = flyer_store, module_store
        flyer = flyer_store.get(include=["embeddings", "metadatas"]) if flyer_store else None
        flyer_names = {m["studiengang"] for m in flyer["metadatas"]} if flyer else set()
        self.programs = sorted({m["studiengang"] for m in modules} | flyer_names)
        self.centroids = {}
        for p in self.programs:
            ids = self.indices(p)
            vectors = self.V[ids] if ids else np.array([normiere(np.asarray(v) - self.middle)
                for v, m in zip(flyer["embeddings"], flyer["metadatas"]) if m["studiengang"] == p])
            self.centroids[p] = normiere(vectors.mean(axis=0))

    @classmethod
    def aus_datenbank(cls):
        from sentence_transformers import SentenceTransformer
        client = chromadb.PersistentClient(path=DB_PFAD)
        modules = client.get_collection(SAMMLUNG)
        data = modules.get(include=["embeddings", "metadatas"])
        try:
            flyers = client.get_collection(FLYER_SAMMLUNG)
        except Exception:
            flyers = None
        return cls(data["embeddings"], data["metadatas"], SentenceTransformer(MODELL).encode, flyers, modules)

    def indices(self, program):
        return [i for i, m in enumerate(self.modules) if m["studiengang"] == program]

    def embed_text(self, text):
        return normiere(np.asarray(self.embed(text), dtype=float) - self.middle)

    def _verlauf(self, answers, questions):
        labels = {v: k for k, v in ANTWORTEN.items()}
        return "\n".join(f"Frage: {questions.get(k, '')}\nAntwort: {labels.get(v, v)}"
                         for k, v in answers.items())[-5000:]

    def _suche(self, verlauf, kandidaten=()):
        query = normiere(np.asarray(self.embed(verlauf), dtype=float)).tolist()
        for quelle, store in (("Modulhandbuch", self.module_store), ("Flyer", self.flyer_store)):
            if store is None or store.count() == 0:
                continue
            treffer = []
            if kandidaten:
                for name in kandidaten:
                    ziel = name
                    if not ziel: continue
                    result = store.query(query_embeddings=[query], where={"studiengang": ziel}, n_results=1,
                                         include=["documents", "metadatas", "distances"])
                    treffer.extend(zip(result["documents"][0], result["metadatas"][0], result["distances"][0]))
            else:
                result = store.query(query_embeddings=[query], n_results=min(12, store.count()),
                                     include=["documents", "metadatas", "distances"])
                treffer = list(zip(result["documents"][0], result["metadatas"][0], result["distances"][0]))
            relevant = [(doc, meta, float(dist)) for doc, meta, dist in treffer if dist <= DISTANZ_GRENZE]
            if relevant: return quelle, relevant[:5]
        return "keine Quelle", []

    def _ollama_frage(self, questions, verlauf, kontext, kandidaten):
        from langchain_ollama import ChatOllama
        from langchain_core.messages import HumanMessage, SystemMessage
        system = """Du bist der HSD Study-Finder. Stelle eine kurze, konkrete Frage, die anhand der Inhalte zwischen den zwei Studiengang-Kandidaten unterscheidet. Frage nach greifbaren Tätigkeiten und Schwerpunkten, nicht nach abstrakten „Systemen“ oder großen Versprechen. Bei passenden Inhalten vergleiche zum Beispiel Daten auswerten oder Software schreiben mit Elektronik aufbauen oder Signale untersuchen oder Medien gestalten. Nimm solche Tätigkeiten nur, wenn sie in den Treffern vorkommen. Keine Werbesprache wie „Welt verändern“, „Zukunft gestalten“ oder „Teil von Systemen sein“. Nutze einfache Wörter, keine Modulnamen, Modulcodes, Fachsprache, Dateinamen oder erfundenen Szenen. Frage nach Interesse, nie nach Wichtigkeit oder Einfluss. Nutze Treffer nur als Faktenhilfe; einzelne Modulthemen dürfen nicht die Frage bestimmen. Wiederhole weder ein Thema noch eine ähnliche Frage aus dem Verlauf. Erfinde keine Fähigkeiten oder Studienvorlieben aus privaten Erlebnissen. Formuliere question und reason in einfachem Deutsch. Gib zusätzlich einen kurzen `reason` zurück: Welches Signal wurde aufgegriffen, warum passt dieser konkrete Fokus und warum ist die Frage offen oder geschlossen? Höchstens 25 Wörter, neutral, ohne erfundene Begründung oder Gedankenkette. `answer_type` ist text für offene Fragen oder buttons für eine einzelne Ja/Nein-Frage. Gib ausschließlich JSON mit question, answer_type und reason zurück."""
        alte = "\n".join(questions.values())
        llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_URL, temperature=0.3, format="json", num_predict=180, validate_model_on_init=True, client_kwargs={"timeout": OLLAMA_TIMEOUT})
        def kern(text):
            text = re.sub(r"^(?:interessierst du dich (?:dafür|für)|würdest du gern|möchtest du|macht es dir spaß|hast du lust|kannst du dir vorstellen)\s*,?\s*", "", text.lower())
            return re.sub(r"\W+", "", text)
        bisher = [(kern(q), normiere(np.asarray(self.embed(q), dtype=float))) for q in questions.values()]
        letzter_fehler = "keine Antwort vom Modell"
        abgelehnt = []
        for versuch in range(3):
            prompt = (f"Bisheriger Dialog:\n{verlauf}\n\nFruehere Fragen (nicht wiederholen):\n{alte}"
                      f"\n\nKonkreter Unterschied in Tätigkeiten aus den Treffern, der diese Studiengang-Kandidaten trennt; keine Werbephrase und Namen nicht ausgeben: {', '.join(kandidaten)}"
                      f"\n\nTreffer aus der Quelle {kontext[0]}:\n" +
                      "\n".join(f"- {m.get('studiengang','')}: {d[:550]}" for d, m, _ in kontext[1]) +
                      f"\n\nSchon abgelehnte Fragevorschläge: {' | '.join(abgelehnt)}")
            if versuch:
                prompt += "\nFormuliere eine bodenständige Frage zu einer konkreten Tätigkeit, die zwischen den Kandidaten unterscheidet. Keine Werbesprache und keine abstrakten Zukunftsversprechen."
            raw = llm.invoke([SystemMessage(content=system), HumanMessage(content=prompt)]).content
            try:
                data = json.loads(raw.strip())
                if not isinstance(data, dict): raise ValueError("Antwort ist kein JSON-Objekt")
            except (json.JSONDecodeError, TypeError, ValueError) as exc:
                letzter_fehler = f"Ungültige JSON-Antwort: {exc}"
                continue
            frage = ohne_codes(str(data.get("question", ""))).strip()
            art = data.get("answer_type")
            norm, vektor = kern(frage), normiere(np.asarray(self.embed(frage), dtype=float))
            similar = any(difflib.SequenceMatcher(None, norm, q).ratio() >= 0.86 or vektor @ alt >= 0.82 for q, alt in bisher)
            unpassend = re.search(r"\b(?:wichtig\w*|relevant\w*|kenntnisse|fähigkeiten|kompetenzen|einsetzen|eingesetzt|anwenden|übertragen|botschaft\w*)\b", frage, re.I) or WERBESPRACHE.search(frage)
            if 8 < len(frage) < 240 and not unpassend and not similar:
                grund = ohne_codes(str(data.get("reason", ""))).strip()
                if WERBESPRACHE.search(grund): grund = ""
                return frage.rstrip("?") + "?", "text" if art != "buttons" or re.search(r"^\s*(?:was|wie|welche[snr]?|welcher|warum|wieso|erzähl|beschreib)\b|\b(?:oder|am meisten|zum beispiel)\b|[,;].{2,}(?:,|oder)", frage, re.I) else "buttons", grund[:220]
            letzter_fehler = "Frage wiederholt ein früheres Thema" if similar else "Frage ist leer, zu kurz oder unpassend"
            if frage: abgelehnt.append(frage)
        return None, "text", f"Nach drei Versuchen blieb keine brauchbare neue Frage übrig: {letzter_fehler}."

    def next_question(self, answers, questions):
        n = len(answers)
        if n == 0:
            grund = "**Signal:** Noch keine Antworten. **Formulierung:** Die einzige festgelegte Startfrage ist offen, damit du selbst dein Interesse beschreibst. **Ziel:** Ein neutrales erstes Signal für das Profil sammeln."
            print(f"Frage 1: {ohne_codes(STARTFRAGE)}\n{grund}")
            return "interessen", STARTFRAGE, "text", "", "", grund
        verlauf = self._verlauf(answers, questions)
        letzter = next(reversed(answers))
        letzte_antwort = answers[letzter]
        signal = letzte_antwort if isinstance(letzte_antwort, str) else next(
            (k for k, v in ANTWORTEN.items() if v == letzte_antwort), str(letzte_antwort))
        query = letzte_antwort if isinstance(letzte_antwort, str) else f"Frage: {questions.get(letzter, '')}\nAntwort: {signal}"
        profil = self.profile(answers, questions)
        rang = self.ranking(profil)
        kandidaten = [name for name, _ in rang[:2]]
        kontext = self._suche(query, kandidaten)
        try:
            frage, art, grund = self._ollama_frage(questions, verlauf, kontext, kandidaten)
            fallback = not frage
            if fallback:
                themen = list(dict.fromkeys(ohne_codes(m.get("titel", "")).strip()
                    for _, m, _ in kontext[1] if m.get("titel")))
                if len(themen) >= 2:
                    frage = f"Was würdest du lieber näher kennenlernen: {themen[0]} oder {themen[1]}?"
                else:
                    frage = f"Was interessiert dich mehr: {kandidaten[0]} oder {kandidaten[1]}?"
                grund = "Ollama wiederholte ein Thema; deshalb fragt eine offene Vergleichsfrage nach den beiden aktuell führenden Schwerpunkten."
            letzte = ohne_codes(str(signal))[:140]
            unterschied = " und ".join(kandidaten)
            rangtext = f"Im aktuellen Profil liegen {unterschied} vorne." if kandidaten else "Das Profil enthält noch keine klare Richtung."
            ziel = f"Deine Antwort soll zwischen {unterschied} unterscheiden und das Profil aktualisieren." if kandidaten else "Die Antwort soll ein erstes auswertbares Signal liefern."
            struktur = "offene Freitextform lässt deine eigenen Schwerpunkte zu" if art == "text" else "Ja/Nein-Form prüft eine einzelne Neigung"
            formulierung = "Eine offene Vergleichsfrage aus den beiden aktuell führenden Schwerpunkten." if fallback else f"Ollama ({OLLAMA_MODEL}) griff dieses Signal auf. {grund or 'Der Fokus knüpft an deine letzte Antwort an.'}"
            erklärung = (f"**Ausgangssignal:** {n} bisherige Antworten; zuletzt: „{letzte}“. "
                         f"Quelle: {kontext[0]}. {rangtext} Frühere Fragen wurden auf Ähnlichkeit geprüft.\n\n"
                         f"**Formulierung:** {formulierung} Die {struktur}; die Frage deutet keine Antwort an.\n\n"
                         f"**Ziel:** {ziel}")
            print(f"Frage {n + 1}: {frage}\n{erklärung}")
            return f"vergleich|{n}" if fallback else f"ollama|{n}", frage, "text" if fallback else art, kontext[0], "", erklärung
        except Exception as exc:
            details = f"{type(exc).__name__}: {exc}"
            erklärung = f"**Ausgangssignal:** {n} Antworten und die aktuelle Profilrangfolge. **Formulierung:** Ollama konnte keine sichere neue Frage liefern. **Ziel:** Die Frage wurde nicht angezeigt; du kannst den Aufruf wiederholen oder das Ergebnis ansehen."
            print(f"Ollama-Fehler ({OLLAMA_MODEL} bei {OLLAMA_URL}, Timeout {OLLAMA_TIMEOUT}s): {details}")
            return None, "", "", kontext[0], details, erklärung

    def profile(self, answers, questions=None):
        questions, signals = questions or {}, []
        for key, answer in answers.items():
            if isinstance(answer, str):
                for part in TRENNER.split(answer):
                    if len(part.strip()) < 3 or re.search(r"\b(?:weiß nicht|keine ahnung|unsicher)\b", part, re.I):
                        continue
                    sign = -1 if key == "offen|abneigung" or VERNEINUNG.search(part) else 1
                    signals.append((self.embed_text(VERNEINUNG.sub("", part).strip()), sign))
            elif answer and questions.get(key):
                signals.append((self.embed_text(questions[key]), float(answer)))
        dim = self.V.shape[1]
        liked = [v * w for v, w in signals if w > 0]
        disliked = [-w * v for v, w in signals if w < 0]
        pos = np.mean(liked, axis=0) if liked else np.zeros(dim)
        neg = np.mean(disliked, axis=0) if disliked else np.zeros(dim)
        return normiere(BETA * pos - GAMMA * neg)

    def ranking(self, profile):
        if not np.linalg.norm(profile):
            return [(p, 0.0) for p in self.programs]
        return sorted(((p, float(np.clip(50 + 50 * profile @ self.centroids[p], 0, 100)))
                       for p in self.programs), key=lambda x: x[1], reverse=True)

    def abschluss(self, profile, answers):
        rank = self.ranking(profile)
        score = rank[0][1] if rank else 0
        abstand = score - rank[1][1] if len(rank) > 1 else 0
        klar = score >= 72 and abstand >= 15
        fertig = len(answers) >= MAX_FRAGEN or (len(answers) >= MIN_FRAGEN and klar)
        grund = f"Nach {len(answers)} Antworten liegt {rank[0][0]} bei {score:.0f} % und {abstand:.0f} Punkte vor Platz 2." if rank else "Es liegen keine Rangdaten vor."
        return fertig, grund

    def ist_fertig(self, profile, answers):
        return self.abschluss(profile, answers)[0]

    def bestes_modul(self, program, profile):
        ids = self.indices(program)
        return self.modules[max(ids, key=lambda i: self.V[i] @ profile)] if ids else None

def erklaere(modul):
    try:
        from langchain_ollama import ChatOllama
        from langchain_core.messages import HumanMessage, SystemMessage
        system = "Fasse den Studieninhalt in einem kurzen, einfachen Satz zusammen. Keine Modulnamen, Modulcodes, Fachwörter oder erfundenen Beispiele und Situationen."
        user = f"{ohne_codes(modul['titel'])}: {ohne_codes(modul['inhalt'][:300])}"
        return ohne_codes(ChatOllama(model="llama3", temperature=0.2).invoke(
            [SystemMessage(content=system), HumanMessage(content=user)]).content.strip())
    except Exception:
        return ""
