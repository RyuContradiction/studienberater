# Studienberater: Code Zeile für Zeile

Diese Datei bezieht sich auf den Stand des Branches `Michael`. Die ausführbare Software steht in den `.py`-Dateien; hier wird sie erklärt. Die vorhandene [Gesamterklärung](CODE_ERKLAERUNG.md) beschreibt zusätzlich, wie alle Dateien zusammenarbeiten.

## `katalog.py`

```python
"""Explizite, überprüfbare Dokumentzuordnung für die manuelle Projekt-Auswahl.

Die DAISY-Dokumente tragen unterschiedliche Bezeichnungen und möglicherweise
unterschiedliche Prüfungsstände. Diese Zuordnung ist vorläufig.
"""
```
Dieser Text zwischen dreifachen Anführungszeichen ist der Modul-Docstring. Er beschreibt die Datei. Die Hinweise zu DAISY besagen, dass die Zuordnung von Flyer und Handbuch noch überprüft werden muss. Die Leerzeile dient der Lesbarkeit.

```python
from pathlib import Path
```
Importiert `Path`, eine Klasse zum Bearbeiten von Dateipfaden.

```python
MANUELL = Path(__file__).resolve().parent / "datensammlung" / "Manuell"
```
`__file__` bezeichnet diese Python-Datei. `Path(...)` macht daraus ein Pfadobjekt, `resolve()` einen absoluten Pfad und `.parent` den Projektordner. Die `/`-Operatoren hängen die beiden Unterordner an. `MANUELL` enthält anschließend den Pfad zum Dokumentenordner.

```python
PROGRAMME = {
```
Beginnt ein Wörterbuch mit Studiengangskürzeln als Schlüsseln. Die Werte sind jeweils weitere Wörterbücher.

```python
    "aia": {"name": "Architektur und Innenarchitektur (B.A.)", "flyer": "HSD_Studiengangflyer_baaia.pdf", "handbuch": "BA AIA Modulhandbuch 28.07.2025.pdf"},
```
Ordnet dem Kürzel `aia` einen Anzeigenamen, einen Flyer und ein Handbuch zu. Die Dateinamen werden später relativ zu `MANUELL` gesucht.

```python
    "bba": {"name": "Business Administration (B.A.)", "flyer": "HSD_Studiengangflyer_bba.pdf", "handbuch": "Modulhandbuch BBA (PO 2024)_Stand_08_2025.pdf"},
```
Dieselbe Zuordnung für Business Administration mit dem internen Kürzel `bba`.

```python
    "bmi": {"name": "Medieninformatik (B.Sc.)", "flyer": "HSD_Studiengangflyer_bmi.pdf", "handbuch": "BMI_MHB_PO2025_V1.0.pdf"},
```
Zuordnung für Medieninformatik. `BMI` in den Dateinamen ist Teil des Dateinamens; die Bedeutung der Felder bleibt dieselbe.

```python
    "bmt": {"name": "Medientechnik (B.Eng.)", "flyer": "HSD_Studiengangflyer_bmt.pdf", "handbuch": "BMT_MHB_PO2025_V1.0.pdf"},
```
Zuordnung für Medientechnik.

```python
    "btub": {"name": "Ton und Bild (B.Eng.)", "flyer": "HSD_Studiengangflyer_btub.pdf", "handbuch": "Modulhandbuch_BTuB2018.pdf"},
```
Zuordnung für Ton und Bild.

```python
    "daisy": {"name": "Data Science and Artificial Intelligence (DAISY, B.Sc.)", "flyer": "HSD_Studiengangflyer_daisy.pdf", "handbuch": "MHB DAISY 2026 v8.0.pdf", "hinweis": "Flyer und Handbuch tragen unterschiedliche Bezeichnungen; Gültigkeit für PO 2026 prüfen."},
```
Zuordnung für DAISY. Zusätzlich enthält `hinweis` den Text, den die Oberfläche zu der noch ungeprüften Dokumentzuordnung anzeigen kann.

```python
    "beit": {"name": "Elektro- und Informationstechnik (B.Eng.)", "flyer": "HSD_Studiengangflyer_beit.pdf", "handbuch": None, "hinweis": "Ein vollständiges Modulhandbuch fehlt in Manuell."},
```
Zuordnung für Elektro- und Informationstechnik. `None` bedeutet, dass hier kein Handbuch eingetragen ist. Diese eine Zeile bildet die verschiedenen Varianten nicht getrennt ab.

```python
}
```
Schließt das Wörterbuch `PROGRAMME`.

```python
def genannte_programme(text):
```
Definiert eine Funktion mit dem Namen `genannte_programme`. Der Parameter `text` erhält den Text, in dem gesucht werden soll.

```python
    """Explizite, eindeutige Nennungen in der letzten Nutzerfrage."""
```
Dieser Funktions-Docstring beschreibt die Absicht: ausdrücklich erwähnte Studiengänge erkennen.

```python
    import re
```
Lädt Pythons Modul für reguläre Ausdrücke. Der Import steht innerhalb der Funktion und wird bei ihrem Aufruf ausgeführt.

```python
    aliases = {"aia": ("architektur und innenarchitektur",), "bba": ("business administration", "bba"),
               "bmi": ("medieninformatik", "bmi"), "bmt": ("medientechnik", "bmt"),
               "btub": ("ton und bild",), "daisy": ("daisy", "data science"),
               "beit": ("elektro- und informationstechnik",)}
```
Definiert pro Kürzel mögliche Schreibweisen. Runde Klammern mit Kommas bilden Tupel. Bei nur einem Eintrag zeigt das abschließende Komma, dass trotzdem ein Tupel gemeint ist. Die Einrückung auf den Folgezeilen dient hier nur der Übersicht; die Definition ist eine zusammenhängende Anweisung.

```python
    return {PROGRAMME[key]["name"] for key, werte in aliases.items()
            if any(re.search(r"(?<!\w)" + re.escape(wert) + r"(?!\w)", text, re.I) for wert in werte)}
```
Die erste Zeile beginnt eine Mengenkomprehension: `aliases.items()` liefert Schlüssel und Schreibweisen. Die zweite prüft mit `any`, ob mindestens eine Schreibweise im Text vorkommt. `re.escape` behandelt sie als wörtlichen Text; `(?<!\w)` und `(?!\w)` verhindern Treffer direkt innerhalb eines anderen Wortes. `re.I` ignoriert Groß-/Kleinschreibung. Für jeden Treffer holt `PROGRAMME[key]["name"]` den Anzeigenamen. `return` gibt die Menge der gefundenen Namen zurück; doppelte Namen kommen in einer Menge nur einmal vor.

Beispiel: `genannte_programme("BBA und Medieninformatik")` liefert eine Menge mit `Business Administration (B.A.)` und `Medieninformatik (B.Sc.)`. Andere Umschreibungen werden nur erkannt, wenn sie in `aliases` stehen.

## `build_db.py`

```python
"""Index der ausdrücklich zugeordneten Dateien aus datensammlung/Manuell bauen."""
```
Modul-Docstring: Dieses Skript erstellt den Suchindex aus den im Katalog zugeordneten Dateien.

```python
import re
```
Importiert reguläre Ausdrücke, später zum Bereinigen der PDF-Texte.

```python
import chromadb
```
Importiert ChromaDB, die lokale Datenbank für Dokumente, Metadaten und Vektoren.

```python
from pypdf import PdfReader
```
Importiert den PDF-Leser zum Extrahieren von Seitentext.

```python
from sentence_transformers import SentenceTransformer
```
Importiert das Modell, das Text in Zahlenvektoren, sogenannte Embeddings, umwandelt.

```python
from finder import DB_PFAD, MODELL, SAMMLUNG
```
Übernimmt den Datenbankpfad, den Namen des Embeddingmodells und den Namen der Handbuchsammlung aus `finder.py`.

```python
from flyer import FLYER_SAMMLUNG, lade_flyer
```
Importiert den Namen der Flyersammlung und die Funktion zum Zerlegen eines Flyers.

```python
from katalog import MANUELL, PROGRAMME
```
Importiert den Dokumentenordner und die ausdrücklichen Dateizuordnungen.

```python
def speichern(client, modell, name, texte, metadaten):
```
Definiert eine Funktion zum Speichern einer Sammlung. `client` ist die Datenbankverbindung, `modell` das Embeddingmodell, `name` der Sammlungsname; `texte` und `metadaten` enthalten die zu speichernden Daten in entsprechender Reihenfolge.

```python
    if not texte:
```
Prüft, ob die Textliste leer ist.

```python
        raise ValueError(f"Keine Inhalte für {name}; bestehende Sammlung bleibt erhalten.")
```
Bricht bei einer leeren Liste mit einem erklärenden Fehler ab. Die bestehende Sammlung wurde an dieser Stelle noch nicht gelöscht. Das `f` vor dem Text erlaubt, den Wert von `name` einzusetzen.

```python
    vektoren = modell.encode(texte, normalize_embeddings=True, show_progress_bar=True)
```
Berechnet für jeden Text einen Vektor. `normalize_embeddings=True` normiert die Vektoren; `show_progress_bar=True` zeigt Fortschritt an. Die Ergebnisse werden in `vektoren` gespeichert.

```python
    if name in [c.name for c in client.list_collections()]:
```
Fragt vorhandene Sammlungen ab, bildet eine Liste ihrer Namen und prüft, ob die gewünschte Sammlung existiert.

```python
        client.delete_collection(name)
```
Löscht die bestehende Sammlung dieses Namens. Sollte ein späterer Speicherschritt fehlschlagen, kann der Neuaufbau unvollständig bleiben.

```python
    sammlung = client.create_collection(name, metadata={"hnsw:space": "cosine"})
```
Erstellt die Sammlung neu. Die Metadaten konfigurieren den Kosinusabstand als Abstandsmaß für den Index.

```python
    for start in range(0, len(texte), 1000):
```
Geht die Texte blockweise durch: Der erste Block beginnt bei 0, der zweite bei 1000 und so weiter.

```python
        ende = min(start + 1000, len(texte))
```
Bestimmt das Ende des aktuellen Blocks. `min` verhindert, dass es über die Anzahl der Texte hinausgeht.

```python
        sammlung.add(ids=[f"{name}-{i}" for i in range(start, ende)],
```
Beginnt das Hinzufügen des Blocks. Die List Comprehension erzeugt eine eindeutige Zeichenketten-ID aus Sammlungsname und laufendem Index für jeden Eintrag.

```python
                     embeddings=vektoren[start:ende].tolist(), documents=texte[start:ende],
```
Übergibt die Vektoren und Texte des aktuellen Blocks. `start:ende` ist ein Ausschnitt; `tolist()` wandelt das Zahlenarray in Python-Listen um.

```python
                     metadatas=metadaten[start:ende])
```
Übergibt die zu denselben Einträgen gehörenden Metadaten und schließt den Funktionsaufruf. Die Reihenfolge in allen drei Listen muss zusammenpassen.

```python
def lese_manuell():
```
Definiert die Funktion zum Lesen aller im Katalog hinterlegten Dokumente.

```python
    flyer_texte, flyer_meta, handbuch_texte, handbuch_meta = [], [], [], []
```
Initialisiert vier getrennte leere Listen: Texte und Metadaten für Flyer sowie Texte und Metadaten für Handbücher.

```python
    for key, program in PROGRAMME.items():
```
Durchläuft alle Katalogeinträge. `key` ist zum Beispiel `bmi`, `program` das zugehörige Wörterbuch.

```python
        for feld in ("flyer", "handbuch"):
```
Prüft nacheinander die beiden möglichen Dokumentfelder.

```python
            datei = program.get(feld)
```
Liest den zugeordneten Dateinamen. `get` liefert `None`, falls das Feld fehlt.

```python
            if datei and not (MANUELL / datei).is_file():
```
Prüft, ob ein Dateiname eingetragen wurde und die entsprechende Datei im Dokumentenordner fehlt. Bei `None` wird die Existenzprüfung übersprungen.

```python
                raise FileNotFoundError(f"Dokument für {program['name']} fehlt: {datei}")
```
Bricht mit einer konkreten Fehlermeldung ab, wenn eine eingetragene Datei nicht existiert.

```python
        for abschnitt in lade_flyer(MANUELL / program["flyer"]):
```
Liest den zugeordneten Flyer und durchläuft seine Abschnitte. `lade_flyer` liefert für jeden Abschnitt unter anderem Text, Quelle und PDF-Seite.

```python
            flyer_texte.append(abschnitt.text)
```
Hängt den Text dieses Abschnitts an die Flyer-Textliste an.

```python
            flyer_meta.append({"program_id": key, "studiengang": program["name"], "abschluss": "Bachelor", "typ": "flyer", "quelle": abschnitt.quelle, "seite": abschnitt.seite, "titel": abschnitt.abschnitt, "inhalt": abschnitt.text, "fachbereich": abschnitt.fachbereich, "abschnitt": abschnitt.abschnitt})
```
Fügt die Metadaten zum selben Abschnitt hinzu: Katalogkürzel, Anzeigename, im aktuellen Katalog festgelegter Bachelorabschluss, Dokumenttyp, Quelldatei, PDF-Seite, Rubrik, Inhalt und Fachbereich. Die Listenposition entspricht dem zuvor angehängten Text.

```python
        if not program.get("handbuch"):
```
Prüft, ob für den Studiengang kein Handbuch eingetragen ist.

```python
            continue
```
Überspringt dann den restlichen Handbuchteil und setzt die äußere Schleife mit dem nächsten Studiengang fort.

```python
        for nummer, seite in enumerate(PdfReader(MANUELL / program["handbuch"]).pages, 1):
```
Öffnet das zugeordnete Handbuch und durchläuft seine PDF-Seiten. `enumerate(..., 1)` liefert jeweils eine bei eins beginnende PDF-Seitenzahl und das Seitenobjekt.

```python
            text = re.sub(r"\s+", " ", seite.extract_text() or "").strip()
```
Extrahiert den Text der Seite. Liefert der PDF-Leser keinen Text, wird eine leere Zeichenkette verwendet. `re.sub` ersetzt Folgen von Leerraum einschließlich Zeilenumbrüchen durch ein Leerzeichen; `strip` entfernt Leerraum am Anfang und Ende.

```python
            if len(text) < 150 or nummer <= 2:
```
Prüft, ob die Seite weniger als 150 Zeichen enthält oder zu den ersten beiden PDF-Seiten gehört.

```python
                continue
```
Überspringt solche Seiten. Das ist eine pauschale Heuristik und kann auch brauchbare Inhalte auslassen.

```python
            # Abschnitte bleiben einer echten PDF-Seite zugeordnet; keine erfundenen Modultitel.
```
Kommentar für Entwickler: Die folgenden Ausschnitte sollen einer tatsächlichen PDF-Seite zugeordnet bleiben. Ein Kommentar führt keine Operation aus.

```python
            for i in range(0, min(len(text), 4500), 900):
```
Erzeugt Startpositionen im Abstand von 900 Zeichen, höchstens bis zu den ersten 4500 Zeichen der Seite.

```python
                teil = text[i:i + 1100].strip()
```
Nimmt ab der jeweiligen Startposition bis zu 1100 Zeichen. Da die Startposition nur um 900 Zeichen steigt, überlappen sich benachbarte Ausschnitte um bis zu 200 Zeichen.

```python
                if len(teil) < 150:
```
Prüft, ob der aktuelle Ausschnitt kürzer als 150 Zeichen ist.

```python
                    continue
```
Verwirft einen solchen kurzen Ausschnitt und geht zur nächsten Startposition.

```python
                handbuch_texte.append(teil)
```
Hängt den akzeptierten Text an die Handbuchliste an.

```python
                handbuch_meta.append({"program_id": key, "studiengang": program["name"], "abschluss": "Bachelor", "typ": "handbuch", "quelle": program["handbuch"], "seite": nummer, "titel": f"Handbuchseite {nummer}", "inhalt": teil})
```
Hängt die passenden Metadaten an. Der `titel` ist hier nur die neutrale Bezeichnung `Handbuchseite` plus Seitennummer; es wurde kein Modulname erkannt.

```python
    return flyer_texte, flyer_meta, handbuch_texte, handbuch_meta
```
Gibt die vier gefüllten Listen als Tupel zurück.

```python
def main():
```
Definiert den Haupteinstieg des Skripts.

```python
    ft, fm, ht, hm = lese_manuell()
```
Ruft den Dokumentenleser auf und verteilt seine vier Rückgabewerte auf kurze Variablennamen für Flyertexte, Flyermetadaten, Handbuchtexte und Handbuchmetadaten.

```python
    print(f"Manuelle Auswahl: {len(PROGRAMME)} Studiengänge, {len(ft)} Flyer- und {len(ht)} Handbuchabschnitte.")
```
Zeigt die Anzahl der Katalogeinträge und geladenen Abschnitte im Terminal an.

```python
    model = SentenceTransformer(MODELL)
```
Lädt das konfigurierte Embeddingmodell. Je nach lokaler Installation kann das Modell beim ersten Laden heruntergeladen werden müssen.

```python
    client = chromadb.PersistentClient(path=DB_PFAD)
```
Öffnet eine dauerhaft auf dem Datenträger gespeicherte ChromaDB am angegebenen Pfad.

```python
    speichern(client, model, FLYER_SAMMLUNG, ft, fm)
```
Berechnet und speichert die Flyer-Embeddings in der Flyersammlung.

```python
    speichern(client, model, SAMMLUNG, ht, hm)
```
Berechnet und speichert die Handbuch-Embeddings in einer separaten Sammlung.

```python
    print(f"Fertig: Daten in '{DB_PFAD}' gespeichert.")
```
Meldet nach erfolgreichem Aufbau den Speicherort.

```python
if __name__ == "__main__":
```
Prüft, ob die Datei direkt ausgeführt wurde. Beim Import aus einer anderen Datei ist die Bedingung falsch.

```python
    main()
```
Startet in diesem Fall den Datenbankaufbau.
