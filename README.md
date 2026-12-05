# HSD Studienberater

Ein lokaler Prototyp zur Studienorientierung: Die App verbindet ein Gespräch mit ausgewählten Flyern und Modulhandbüchern der HSD. Sie dient der ersten Orientierung und ersetzt keine persönliche Studienberatung.

## Starten

```bash
pip install -r requirements.txt
python build_db.py
ollama pull qwen3:14b
ollama serve
streamlit run app.py
```

`build_db.py` liest ausschließlich die in `katalog.py` ausdrücklich zugeordneten Dateien aus `datensammlung/Manuell`. Es erstellt neue, separate ChromaDB-Sammlungen und lässt die früheren Sammlungen unangetastet. Nach Änderungen an den PDFs oder am Katalog muss der Index neu gebaut und die Streamlit-App neu gestartet werden. Das Embedding-Modell wird beim ersten Start heruntergeladen. Standardmäßig nutzt die App das lokale Ollama-Modell `qwen3:14b`; mit `STUDIENBERATER_MODELL=llama3 streamlit run app.py` kann ein anderes bereits installiertes Modell gewählt werden. Gespräch und abgerufene Auszüge werden an den konfigurierten Ollama-Dienst gesendet.

## Auswahl und Dokumente

Die Seitenleiste filtert Suche und Ergebnis auf die gewählten Studiengänge. Derzeit enthält der Katalog Architektur und Innenarchitektur, Business Administration, Medieninformatik, Medientechnik, Ton und Bild, DAISY sowie Elektro- und Informationstechnik. Nur Bachelor-Dokumente sind enthalten.

Die Zuordnung der DAISY-Dokumente ist vorläufig: Der Flyer und das Modulhandbuch für PO 2026 verwenden unterschiedliche Studiengangsbezeichnungen; ihre Zusammengehörigkeit muss geprüft werden. Für Elektro- und Informationstechnik enthält die manuelle Sammlung aktuell nur den allgemeinen Flyer und kein vollständiges Modulhandbuch. Das Wahlmodulhandbuch wird nicht pauschal als vollständiges Handbuch eingestuft, da es mehrere Studienvarianten betrifft. Die Unterscheidung weiterer Varianten muss anhand bestätigter Zuordnungen ergänzt werden.

Flyer werden anhand ihrer Rubriken und Seiten erschlossen. Handbücher werden als **seitenbezogene Textauszüge**, nicht als zuverlässig erkannte einzelne Module, indexiert. Tabellen, mehrspaltige Texte und Seitenumbrüche können fehlerhaft oder unvollständig extrahiert werden. Quellenangaben beziehen sich auf die Seitenzählung der PDF-Datei.

## Beratung und Ergebnis

Nach der ersten Antwort soll die KI zunächst fachübergreifende Tätigkeiten und Interessen als Beispiele anbieten, damit die Person ihre Vorlieben konkretisieren kann. Bis zu drei aussagekräftige Antworten dienen als grobe Orientierungsphase; bei einer ausdrücklichen Frage nach Studiengängen oder einem ausdrücklich genannten Studiengang kann die App früher konkrete Informationen zeigen. Die Gesprächsantwort wird individuell durch das Modell erzeugt. Eine automatische Regel ergänzt Handbuchauszüge, sobald nach Details wie Modulen, Semestern oder Prüfungen gefragt wird oder das Gespräch in die Vertiefung übergeht. Die Regel ist keine Entscheidung eines zusätzlichen Sprachmodells und kann im Einzelfall falsch auslösen. Bei einer ausdrücklichen Nennung eines erkannten Studiengangs werden dessen Quellen bevorzugt. Nach der Orientierungsphase wird der KI die gleiche vollständige Rangfolge übergeben, die auch das Ergebnis verwendet; die vorderen Kandidaten werden bei der Quellenwahl berücksichtigt. Die KI wird angewiesen, bei Empfehlungen dieser Rangfolge zu folgen. Da ihre freie Textausgabe nicht durch eine strukturierte Ausgabe erzwungen wird, kann sie dennoch davon abweichen.

Die Ergebnisliste vergleicht die Antworten mit Embeddings der Flyer und vorhandenen Handbuchauszüge. Zuerst wird je Studiengang und Dokumenttyp ein mittlerer Vektor gebildet; Flyer und Handbuch werden anschließend gleich gewichtet. Fehlt ein Handbuch, beruht das Ergebnis nur auf dem Flyer. Die Werte sind Orientierungspunkte, **keine Eignungswahrscheinlichkeiten**. Sie sind nicht empirisch kalibriert und kein vollständiger Studienvergleich. „Erfinden“ wird beim Embedding vorsichtig um mögliche digitale Entwicklungen ergänzt, solange kein ausdrücklicher anderer Bereich genannt ist; dies ist eine Annahme und wird in der Erklärung kenntlich gemacht. Gesprächssteuerung wird teilweise herausgefiltert; die Analyse von Interessen, Verneinungen und komplexen Aussagen bleibt heuristisch und kann falsch sein. „Warum?“ zeigt maximal fünf rechnerische Beiträge, nicht eine Erklärung des Sprachmodells.

Auf Wunsch oder spätestens nach zwölf Antworten erscheint das Ergebnis. Der Wunsch, fertig zu sein oder die Ergebnisse zu sehen, beendet das Gespräch ebenfalls. Die Suche und das Ranking benötigen keine zusätzlichen LLM-Aufrufe; für eine Antwort wird das Modell einmal aufgerufen. Ist es nicht erreichbar, erscheint ein Hinweis und eine vorbereitete Frage. Meldet das Modell ein Ausgabelimit, wird ein angefangener letzter Satz nach Möglichkeit entfernt und die Kürzung angezeigt.

## Quellenprüfung und Grenzen

Dateiname und PDF-Seite der genutzten Auszüge lassen sich im Gespräch anzeigen. Der Code prüft lediglich, ob zitierte Datei und Seite im übergebenen Material vorkommen. Eine fehlende oder unbekannte Quellenangabe löst einen Hinweis aus, die Antwort bleibt sichtbar. **Dieser formale Check prüft nicht, ob die Aussage aus dem Dokument folgt oder sachlich korrekt ist.** Auch die KI kann sich bei einer Empfehlung irren.

In `abgabe/` liegen Paper- und Posterentwürfe sowie eine frühere explorative Retrieval-Auswertung. Diese beziehen sich auf einen früheren Daten- und Implementierungsstand und müssen vor einer Abgabe an den aktuellen Katalog, die Indexzahlen und die Ergebnisse einer erneuten Evaluation angepasst werden.

## Dateien

- `katalog.py`: ausdrücklich zugeordnete Studiengänge und Dokumente.
- `build_db.py`: Indexierung der manuellen Auswahl.
- `flyer.py`: Flyeraufbereitung und Suche.
- `finder.py`: Embedding-Profil und Ranking.
- `beratung.py`: Gesprächsanbindung und automatische Dokumentwahl.
- `app.py`: Oberfläche, Auswahl und Ergebnisse.
- `test_*.py`: Regressionstests, ausführbar mit `python -m pytest -q`.
