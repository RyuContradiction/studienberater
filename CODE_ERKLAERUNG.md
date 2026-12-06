# Erklärung des Studienberater-Codes auf Branch Michael

Die folgenden Abschnitte gehen die Python-Dateien in Ausführungsreihenfolge und die Anweisungen innerhalb der Funktionen durch. Mehrzeilige Ausdrücke und gleichartige Einträge sind zusammen erklärt. Zeilennummern können sich bei späteren Änderungen verschieben.

## Gesamtbild

1. `katalog.py` bestimmt, welche PDFs und Studiengänge berücksichtigt werden.
2. `build_db.py` liest diese PDFs mit Hilfe von `flyer.py`, berechnet Embeddings und speichert zwei Datenbanksammlungen.
3. `app.py` startet die Oberfläche. `finder.py` berechnet aus Antworten ein Profil und eine Rangfolge.
4. `flyer.py` sucht passende Flyerauszüge; `beratung.py` entscheidet, wann zusätzlich Handbuchtexte genutzt werden, und fordert eine Antwort beim lokalen Sprachmodell an.
5. Die Testdateien prüfen Teile dieser Verarbeitung. `loader.py` und `themen.py` gehören zur früheren Frage- und Modulverarbeitung; die aktuelle App ruft sie nicht direkt auf, Tests und Kompatibilitätswege nutzen sie aber noch.

**Begriffe:** Ein Embedding ist ein Zahlenvektor, der einen Text repräsentiert. Ähnliche Vektoren deuten auf thematische Ähnlichkeit hin. Ein Sprachmodell erzeugt dagegen die Antworttexte. Die Rangfolge ist eine Heuristik und keine Eignungswahrscheinlichkeit. Eine Quellenangabe wird nur formal, nicht auf inhaltliche Richtigkeit geprüft.

## `katalog.py`: Dokumente und Namen

- Der Text zwischen den dreifachen Anführungszeichen beschreibt die Datei und weist auf die vorläufige DAISY-Zuordnung hin.
- `from pathlib import Path` importiert eine Klasse für Dateipfade.
- `MANUELL = ...` bildet den absoluten Pfad zu `datensammlung/Manuell` ausgehend vom Speicherort dieser Python-Datei.
- `PROGRAMME = {...}` ist ein Wörterbuch mit internen Kürzeln wie `bmi`. Jeder Eintrag enthält den sichtbaren Namen sowie Dateinamen von Flyer und Handbuch. `None` bedeutet, dass hier kein Handbuch zugeordnet ist. Der optionale `hinweis` wird in der Oberfläche angezeigt. Die einzelnen Zeilen sind Daten und folgen demselben Aufbau.
- `genannte_programme(text)` importiert `re` für reguläre Ausdrücke und legt unter `aliases` erkennbare Namen und Abkürzungen je Studiengang fest.
- Die abschließende Mengenoperation `{... for ... if ...}` durchsucht den Text ohne Beachtung der Großschreibung. `re.escape` behandelt den Namen als Text; `(?<!\w)` und `(?!\w)` verhindern Treffer mitten in einem Wort. Zurück kommen die sichtbaren Namen der gefundenen Studiengänge.

## `build_db.py`: Index aufbauen

- Die Imports laden reguläre Ausdrücke, ChromaDB, PDF-Leser, Embeddingmodell, Konfiguration und Katalog.
- `speichern(client, modell, name, texte, metadaten)` erstellt eine Sammlung. `if not texte` bricht bei leerem Inhalt ab, bevor eine bestehende Sammlung gelöscht wird.
- `modell.encode(...)` erzeugt normierte Embeddings und zeigt einen Fortschrittsbalken.
- `if name in [...]` prüft, ob die Sammlung bereits existiert; `delete_collection` entfernt sie dann. Danach erstellt `create_collection` sie mit Kosinusabstand neu.
- Die Schleife über `range(0, len(texte), 1000)` verarbeitet höchstens 1000 Einträge je Schreibvorgang. `ende = min(...)` begrenzt den letzten Block.
- `sammlung.add(...)` speichert eindeutige IDs, Vektoren, Dokumenttexte und Metadaten mit passenden Indizes. Wenn nach dem Löschen ein Schreibfehler auftritt, kann die Sammlung unvollständig sein; der Neuaufbau ist nicht atomar.
- `lese_manuell()` beginnt mit vier Listen: Texte und Metadaten jeweils für Flyer und Handbücher.
- Die äußere Schleife durchläuft den Katalog. Die erste innere Schleife prüft für `flyer` und `handbuch`, ob jede eingetragene Datei existiert. Eine fehlende Datei löst `FileNotFoundError` mit Studiengang und Dateiname aus.
- `for abschnitt in lade_flyer(...)` liest Flyerabschnitte. `append` speichert Text und Metadaten wie Studiengang, Abschluss, PDF-Seite, Quelle und Rubrik. Der Abschluss wird für diesen ausdrücklich auf Bachelor begrenzten Katalog festgesetzt.
- `if not program.get("handbuch"): continue` überspringt Studiengänge ohne Handbuchzuordnung.
- `enumerate(...pages, 1)` liest Handbuchseiten und beginnt die Seitennummerierung bei eins.
- `re.sub(r"\s+", " ", ...)` ersetzt Zeilenumbrüche und andere Leerzeichenfolgen durch ein Leerzeichen. Sehr kurze Seiten und die ersten beiden Seiten werden übersprungen.
- Die innere `range`-Schleife nimmt pro Seite maximal die ersten 4500 Zeichen in überlappenden Abschnitten: Beginn alle 900 Zeichen, Länge höchstens 1100. Abschnitte unter 150 Zeichen werden verworfen.
- Die folgenden `append`-Zeilen speichern Abschnitt und Metadaten. `Handbuchseite {nummer}` ist ein neutraler Titel, kein erkannter Modulname. Die gespeicherte Seitenzahl ist die PDF-Seitennummer.
- `return flyer_texte, ...` gibt die vier Listen zurück.
- `main()` liest die Daten, meldet die Anzahl, lädt das Embeddingmodell und den Chroma-Client und speichert Flyer- und Handbuchsammlung getrennt.
- `if __name__ == "__main__": main()` führt den Neuaufbau nur beim direkten Aufruf `python build_db.py` aus, nicht beim Import.

## `flyer.py`: Flyer zerlegen und suchen

- Die Imports laden Datenklassen, Pfade, Zufall, reguläre Ausdrücke, den PDF-Leser und `hat_anhaltspunkt` aus der Beratung.
- `FLYER_ORDNER` ist ein älterer Standardordner für `lade_alle_flyer`; der aktive Datenbankaufbau übergibt dagegen Dateien aus `MANUELL` direkt an `lade_flyer`. `FLYER_SAMMLUNG` ist der Chroma-Name.
- `KOPF` erkennt bestimmte Bachelor-/Master-Abschlussüberschriften; `RUBRIK` erkennt einige typische Abschnittsüberschriften. Beide sind Suchmuster, keine vollständigen PDF-Parser.
- `@dataclass class FlyerAbschnitt` definiert ein Datenobjekt mit Quelle, PDF-Seite, Text, Studiengang, Abschluss, Fachbereich und Rubrik. Nicht erkannte Metadaten erhalten Standardwerte.
- `_bereinigen(text)` entfernt vermutete Silbentrennung am Zeilenende und wiederholte Leerzeichen; anschließend werden äußere Leerzeichen entfernt.
- `metadaten_aus_kopf(text)` bereinigt den Text und nimmt den Bereich vor `Hochschule Düsseldorf` als Titelbereich. Wird dort kein Abschluss gefunden, gibt die Funktion dreimal `Unbekannt` zurück. Andernfalls extrahieren `match.group(1)`, `re.sub` und ein weiteres Suchmuster Abschluss, Name und Fachbereich. Fehlt der Fachbereich, bleibt er unbekannt.
- `lade_flyer(pfad)` liest und bereinigt jede PDF-Seite; aus der ersten Seite werden Metadaten abgeleitet. `abschnitte` sammelt die Ergebnisse, `aktuelle_rubrik` beginnt bei `Allgemein`.
- `enumerate(seiten, 1)` zählt PDF-Seiten ab eins. `RUBRIK.finditer` findet Überschriften auf der jeweiligen Seite.
- Die Schleife `for match in treffer + [None]` verarbeitet zunächst Text vor jeder Rubrik und anschließend mit dem Sentinel `None` den Rest der Seite. `start` und `ende` markieren die Ausschnittgrenzen.
- Die `range`-Schleife erstellt überlappende Abschnitte mit maximal 900 Zeichen und 700 Zeichen Schrittweite. Abschnitte mit mindestens 100 Zeichen werden als `FlyerAbschnitt` gespeichert.
- Falls eine Rubrik gefunden wurde, aktualisieren die letzten beiden Zeilen des Blocks ihren Namen und den Startpunkt für den nächsten Abschnitt. Die Rubrik bleibt auch auf der nächsten Seite erhalten.
- `lade_alle_flyer` sucht PDFs im angegebenen Ordner und führt deren Abschnitte in einer Liste zusammen. Der aktuelle Aufbau verwendet stattdessen den expliziten Katalog.

### `flyer_kontext(...)`

- `sammlung.count()` prüft, ob Dokumente vorhanden sind; bei null wird ein leerer Text zurückgegeben.
- `antworten = [...]` sammelt Nutzernachrichten mit einem erkannten Anhaltspunkt. Es werden nur die letzten vier für die Suche zusammengefügt.
- Für bestimmte Formulierungen zu Produktentwicklung oder Erfinden ergänzt der Code zusätzliche Suchbegriffe. Dies ist eine feste Heuristik, keine allgemeine Bedeutungsanalyse.
- `sammlung.query(...)` berechnet das Embedding der Suche und fragt Treffer samt Dokument und Metadaten ab. `n_results=count` fordert zunächst alle Treffer an; `zip` paart Texte und Metadaten.
- Falls keine geeignete Antwort vorliegt, lädt `get` alle Einträge und `random.shuffle` mischt sie.
- Anschließend begrenzen `erlaubte_programme` und gegebenenfalls `abschluss` die Treffer. Bei offenem Abschluss werden relevante Bachelor-Treffer bevorzugt, solange nicht explizit Master erwähnt wurde. In der aktuellen App ist der Abschluss fest auf Bachelor gesetzt.
- `bevorzugte_programme` erzeugt eine Positionsliste; `sorted` priorisiert deren Studiengänge. Deshalb kann sich die Reihenfolge gegenüber der reinen semantischen Ähnlichkeit ändern.
- Die erste Auswahlschleife nimmt bis zum Limit Treffer aus unterschiedlichen Quelldateien. Die zweite sucht zu jeder gewählten Quelle zusätzlich einen Profilabschnitt, falls vorhanden.
- Der letzte `return` formatiert die Texte mit PDF-Datei, Seite und weiteren Metadaten. Diese Auszüge werden dem Sprachmodell als Kontext gegeben und in der Oberfläche angezeigt.
- `passende_modulprogramme` ist eine separate Zuordnungshilfe: Die innere Funktion entfernt Abschlusskürzel und Sonderzeichen; anschließend werden nur normalisierte Namen mit exakt passendem Abschluss abgeglichen. Die aktuelle Oberfläche ruft sie nicht auf, Tests decken sie ab.

## `finder.py`: Embeddings und Rangfolge

- Die Imports laden Pfade, Umgebungsvariablen, reguläre Ausdrücke, ChromaDB, NumPy und ältere Themenlisten.
- `MODELL` bezeichnet das mehrsprachige Embeddingmodell; `DB_PFAD` und `SAMMLUNG` bestimmen Pfad und Handbuchsammlung. `ANTWORTEN` und `MIN_FRAGEN` gehören zum älteren Frageweg; `MAX_FRAGEN` wird in der aktuellen Oberfläche verwendet. `BETA` und `GAMMA` gewichten positive und negative Signale.
- `TRENNER` zerlegt Freitext an Satzzeichen und einigen Bindewörtern; `VERNEINUNG` erkennt ausgewählte negative Wörter. Beide sind Heuristiken und verstehen komplexe Verneinungen nicht zuverlässig.
- `normiere(v)` teilt den Vektor durch seine Länge; ein Nullvektor wird durch eins geteilt und bleibt null.
- `ohne_codes(text)` entfernt mit drei Ersetzungen einige Modulcodes und mit einer vierten ein mögliches Präfix. Dieser Helfer wird unter anderem im älteren Code und in Tests verwendet.

### `Finder.__init__`

- `raw = np.asarray(...)` macht aus den Eingabevektoren ein numerisches Array. `self.middle = raw.mean(axis=0)` berechnet den Mittelwert je Dimension.
- `self.V = ...` zieht den Mittelwert von jedem Vektor ab und normiert das Ergebnis. `self.modules` und `self.embed` speichern die Metadaten und die Funktion zum Einbetten von Text.
- `self.programs` sammelt und sortiert eindeutige Studiengangsnamen.
- `self.centroids = {}` beginnt das Wörterbuch mit einem Repräsentanten pro Studiengang.
- Für jeden Studiengang findet `indices` zugehörige Einträge, `typen` deren Dokumenttypen. `mittel` bildet für jeden Typ zunächst einen normierten Mittelwert. Daraus entsteht ein weiterer normierter Mittelwert als Studiengangsvektor. Dadurch werden vorhandene Flyer und Handbücher pro Typ gleich gewichtet, unabhängig von der Anzahl ihrer Abschnitte. Fehlt ein Typ, zählt nur der vorhandene.
- `self.T = None` und `self.D = None` verschieben die teure Erstellung alter Themen- und Detailvektoren bis zu ihrer tatsächlichen Verwendung.
- `_ensure_topics()` berechnet diese alten Vektoren nur einmal. Es ordnet Module den ähnlichsten Themen zu und sortiert breite Themen, wobei Mathematik und Cybersecurity bevorzugt werden. Der aktuelle Chat nutzt diesen Frageweg nicht.
- `aus_datenbank()` lädt beide Sammlungen mit Vektoren und Metadaten, verbindet die Arrays mit `np.concatenate`, fasst die Metadaten zusammen und erstellt einen Finder mit der `encode`-Funktion des Modells.
- `indices(program)` gibt Positionen aller zu einem Studiengang gehörenden Dokumente zurück. `embed_text(text)` bettet einen Text ein, zentriert und normiert ihn. `breadth(topic)` misst, wie breit ein altes Thema über Studiengänge und Dokumente vertreten ist.

### Von Antworten zum Profil

- `signale(answers)` durchläuft jede Antwort mit ihrem Schlüssel. Textantworten werden mit `TRENNER.split` in Teile zerlegt.
- Kurze Teile werden übersprungen; `KI` ist eine ausdrückliche Ausnahme. Einige Füllantworten und Gesprächssteuerungsbegriffe werden ebenfalls gefiltert.
- `negative = ...` erkennt Verneinungen oder Antworten auf eine Abneigungsfrage. `nicht nur` wird vor der Negationsprüfung entfernt, um eine Ergänzung nicht automatisch negativ zu werten.
- `bereinigt = ...` entfernt erkannte Negationswörter für die Einbettung. Bei positivem `Erfinden` ohne einige ausdrücklich ausgeschlossene Bereiche ergänzt der Code eine mögliche digitale Richtung. Das ist eine Annahme und kann falsch sein.
- `signals.append(...)` speichert Originaltext, Vektor und Vorzeichen. Bei alten numerischen Antwortformaten lädt `_ensure_topics` bei Bedarf Themenvektoren; alternativ kann ein Dokumentindex verwendet werden.
- `profil_beitraege` zählt positive und negative Signale und gewichtet sie jeweils durch ihre Gruppengröße. Die Listenkomprehension gibt Text und gewichteten Vektor zurück; neutrale Werte werden ausgelassen.
- `profile` verwendet entweder mitgegebene oder neu berechnete Beiträge, summiert deren Vektoren und normiert die Summe. Das Ergebnis ist das Interessenprofil.
- `erklaerung_ranking` bildet dieselbe Summe und ihre Länge. Falls sie null ist, gibt die Funktion eine leere Liste zurück. Sonst berechnet sie für jeden Text seinen additiven Anteil am rohen Rangwert. Diese Zahlen erklären die Rechnung, nicht die tatsächliche Bedeutung oder fachliche Eignung.
- `ranking` gibt bei Nullprofil überall null aus. Sonst berechnet es `50 + 50 * Profil @ Studiengangsvektor`, begrenzt den Wert auf 0 bis 100 und sortiert absteigend. `@` ist das Skalarprodukt; bei normierten Vektoren entspricht es der Kosinusähnlichkeit. Die Skalierung ist nicht kalibriert.
- `bestes_modul` sucht Dokumente des Studiengangs, bevorzugt Handbuchabschnitte und wählt den Abschnitt mit der höchsten Ähnlichkeit zum Profil. Ohne Treffer gibt es `None` zurück.

### Ältere, weiterhin getestete Funktionen

- `next_question` erzeugt eine feste Einstiegsfrage, dann breite Themenfragen, offene Fragen und Details zu positiv bewerteten Themen. `topics`, `asked_open` und `open_topics` verwalten bereits gestellte und noch freie Fragen. Die aktuelle App ruft stattdessen `beratung.naechste_nachricht` auf.
- `ist_fertig` prüft für den alten Ablauf Mindest-/Höchstzahl und Vorsprung; die aktuelle App verwendet ihre eigene Abschlusslogik.
- `gruende` stellt ältere Themen- und Modulantworten zusammen; die aktuelle App nutzt stattdessen die rechnerischen Beiträge.
- `erklaere` würde mit Ollama einen kurzen Satz zu einem Modul erzeugen und bei jedem Fehler einen leeren Text liefern. Die aktuelle Oberfläche ruft diese Funktion nicht auf. Der Code bleibt für mögliche externe Nutzung erhalten.

## `beratung.py`: Gespräch und Quellen

- Imports laden Umgebungskonfiguration, Protokollierung, Zufall, reguläre Ausdrücke und NumPy.
- `EINSTIEGE` und `ERSATZFRAGEN` sind feste Formulierungen für den Fehlerfall; der Normalfall erzeugt die Nachricht mit dem Sprachmodell.
- `OLLAMA_MODELL = os.getenv(...)` nimmt den Wert der Umgebungsvariable `STUDIENBERATER_MODELL`, sonst `qwen3:14b`.
- `SYSTEM` ist die zentrale Anweisung an das Sprachmodell: verständlich beraten, zunächst offen orientieren, direkte Fragen beantworten, Quellen nennen und die übergebene Rangfolge berücksichtigen. Solche Anweisungen garantieren kein korrektes Verhalten.
- `UNSICHER` erkennt einige Aussagen ohne konkreten Anhaltspunkt.
- `hat_anhaltspunkt(antwort)` entfernt erkannte Unsicherheitsausdrücke, zerlegt Text in Wörter und prüft, ob ein Wort außerhalb einer Füllwortliste mit mindestens drei Zeichen oder das Wort `ki` vorkommt. Das ist eine Faustregel; sie erkennt Interessen nicht zuverlässig semantisch.
- `gespraechsphase(antworten, profil)` sammelt brauchbare Textantworten ohne Abneigungsfrage und gibt `vertiefung` zurück, wenn mindestens vier Antworten, davon drei mit Anhaltspunkt, und ein Profil vorhanden sind; sonst `orientierung`.
- `studiengaenge_gewuenscht(verlauf)` sucht in Nutzernachrichten mit einem regulären Ausdruck nach ausdrücklichen Fragen zu Studiengängen oder einem Vergleich.
- `moechte_beenden(text)` erkennt einige Formulierungen zum Beenden und zum sofortigen Anzeigen des Ergebnisses. Andere Formulierungen können unentdeckt bleiben.
- `orientierung_noetig` zählt Nutzernachrichten mit Anhaltspunkt, filtert bestimmte allgemeine Fragen nach Passung und Ergebnis heraus und verlangt grob drei brauchbare Antworten, außer konkrete Studiengänge wurden ausdrücklich gewünscht.
- `vollstaendige_antwort` sucht Satzenden rückwärts und ignoriert dabei einige Nummerierungen und Abkürzungen. Bei einem Ausgabelimit wird der letzte vollständige Satz behalten; ohne erkennbares Ende wird eine Auslassung angehängt. Die Satzgrenzenerkennung ist heuristisch.
- `braucht_handbuch` verwendet Handbücher bei bestimmten Detailbegriffen in der letzten Nutzernachricht oder ab der Vertiefungsphase. Das Sprachmodell entscheidet hier nicht selbst über den Abruf.
- `modul_kontext` gibt bei Nullprofil nichts zurück. Sonst sortiert es Dokumentpositionen nach Ähnlichkeit, wählt nur Handbuchtexte aus erlaubten Studiengängen und höchstens einen Treffer pro Studiengang und formatiert bis zu `limit` Auszüge mit Quelle und Seite.
- `belegte_auszuege` zerlegt Quellentext anhand von Quellenmarkierungen und Satzgrenzen, verwirft ungeeignete Fragmente und bewertet Sätze mit einer festen Begriffsliste. Es wählt lesbare Auszüge aus unterschiedlichen Dateien. Die Funktion beweist keine sachliche Übereinstimmung einer generierten Aussage.
- `ersatz_aus_quellen` gibt diese Originalauszüge aus oder eine Meldung, dass keine gut lesbaren Stellen gefunden wurden. Die aktuelle `naechste_nachricht` ruft diese Hilfsfunktion nicht auf.

### `naechste_nachricht(...)`

- Die Parameter enthalten Verlauf, optionalen Test-Client, Flyer-/Modulauszüge, Phase, Kandidatenrangfolge, Abschluss und Quellenanforderung. Die Funktion gibt `(Nachricht, Hinweis)` zurück.
- `orientierung = ...` ermittelt den Orientierungszustand. Wenn Quellen vorgeschrieben sind, aber außerhalb der Orientierung keine vorliegen, folgt ein früher Rücksprung mit Fehlermeldung.
- Im `try`-Block werden LangChain-Nachrichtenklassen importiert. Ohne übergebenen Client wird `ChatOllama` erstellt: Modell aus der Umgebung, Temperatur `0.5`, Timeout 60 Sekunden, Ausgabelimit 900 Tokens und deaktiviertes Reasoning, soweit das Modell dies unterstützt.
- `messages` beginnt mit dem allgemeinen Systemprompt. Drei Zweige ergänzen eine Anweisung für frühe Orientierung, ausdrücklich gewünschte Studiengänge oder breitere Fachgebietsberatung.
- Eine weitere Systemnachricht begrenzt den gewünschten Abschluss. Sind Kandidaten vorhanden und ist die Orientierung abgeschlossen, folgt die rechnerische Rangfolge als Anweisung für Empfehlungen.
- Sofern vorhanden, werden Flyer- und Handbuchauszüge als getrennte Systemnachrichten ergänzt.
- Die List Comprehension übersetzt den bisherigen Verlauf in `HumanMessage` und `AIMessage`. Bei leerem Verlauf fordert eine zusätzliche Nachricht eine Begrüßung und Einstiegsfrage an.
- `client.invoke(messages)` sendet die Anfrage. `antwort.content.strip()` liest den Text; eine leere Antwort führt zum Fehlerpfad.
- `response_metadata` wird auf `done_reason == "length"` geprüft. Bei erreichtem Ausgabelimit wird `vollstaendige_antwort` verwendet und ein Hinweis angezeigt.
- `re.findall(...)` extrahiert Zitate im Format `[datei.pdf, Seite N]`. Der anschließende Vergleich kontrolliert nur, ob Dateiname und Seite in den übergebenen Quellentexten vorkommen. Fehlende oder ungültige Zitate erzeugen Hinweise; ob die Aussage aus dem Dokument folgt, wird nicht geprüft.
- `return text, ...` gibt Antwort und Hinweise zurück. `except Exception` protokolliert jeden Fehler und wählt abhängig von der Gesprächslänge einen vorbereiteten Einstieg oder eine Ersatzfrage. Die Oberfläche zeigt den Hinweis an, dass die individuelle Antwort nicht verfügbar ist.

## `app.py`: Oberfläche und Verbindung der Teile

- Die Imports laden Streamlit, Finder, Beratungsfunktionen, Flyer-Suche, Katalog und ChromaDB. `set_page_config` und `title` konfigurieren und zeigen den Seitentitel.
- `@st.cache_resource` speichert die von `lade_finder()` erzeugte Finder-Instanz über Streamlit-Neuausführungen hinweg.
- `namen` sammelt die Katalognamen; `st.sidebar.multiselect` ermöglicht eine Auswahl, standardmäßig alle. Ist die Auswahl leer, zeigt die App eine Warnung und stoppt mit `st.stop()`.
- `abschluss = "Bachelor"` setzt den aktuellen Abschlussfilter. `finder = lade_finder()` lädt Modell und Index; `s = st.session_state` verweist auf den Zustand dieser Sitzung.
- Der Versionsblock initialisiert bei Bedarf Antworten, Abschlussflag, aktuelle Frage und Verlauf. Bei anderer Versionsnummer wird der alte Sitzungszustand geleert.
- Bei geänderter Studiengangsauswahl entfernt der nächste Block gegebenenfalls eine noch nicht beantwortete Assistant-Nachricht und setzt die aktuelle Frage zurück. So kann sie mit neuer Auswahl neu erzeugt werden.
- `profil_cache_antworten` prüft, ob sich Antworten geändert haben. Nur dann werden ihre Embeddingbeiträge erneut berechnet und sitzungsbezogen gespeichert.
- `profil`, `rang` und `phase` berechnen Profil, auf die Auswahl begrenzte Rangfolge und Gesprächsphase.
- `letzte_nutzerfrage`, `studiengaenge` und `orientierungsphase` prüfen die letzte Nutzernachricht und den bisherigen Verlauf auf konkrete Studiengangswünsche und den Orientierungsbedarf.
- `fertig` ist wahr bei manuellem Abschluss oder nach `MAX_FRAGEN` Antworten.
- `zeige_begruendung(name)` zeigt die fünf stärksten absoluten rechnerischen Antwortbeiträge. Bei einem Beitrag mit `erfind` erläutert die Oberfläche die ergänzte digitale Annahme. Danach wird ein ähnlicher Dokumentauszug mit Quelle und Seite gezeigt; ein Hinweis benennt die Grenzen der Rechnung.
- Wenn ein Profil vorliegt und die Orientierung beendet oder das Gespräch fertig ist, zeigt die Seitenleiste bis zu drei vorläufige Studienideen und deren Erklärungen.
- Nach mindestens einer Antwort erlaubt der Seitenleistenknopf, die Auswertung vorzeitig aufzurufen. Er setzt `s.fertig` und startet Streamlit neu.
- Solange nicht fertig und keine aktuelle Frage gespeichert ist, initialisiert die App leere Quellentexte und sucht die letzte Nutzernachricht. `genannt` enthält explizit erwähnte ausgewählte Studiengänge; `prioritaet` bevorzugt diese oder nach der Orientierung die ersten drei Rangplätze.
- Wenn ein Verlauf existiert, öffnet der `try`-Block die Flyersammlung und ruft `flyer_kontext` auf. Bei Fehlern oder leerem Ergebnis wird ein Hinweis zum Datenbankaufbau vorbereitet. Die breite Fehlerbehandlung unterscheidet die Ursachen nicht.
- `braucht_handbuch(...)` steuert, ob zusätzlich `modul_kontext(...)` aufgerufen wird. Explizit genannte Programme begrenzen dann die Suche, sonst die aktuelle Auswahl.
- `kandidaten` formatiert die Rangliste für das Sprachmodell, sofern ein Profil existiert und die Orientierung vorbei ist.
- `naechste_nachricht(...)` erzeugt die Antwort und einen Hinweis. Anschließend vereinigt die App den Flyerhinweis mit dem Modellhinweis.
- `s.frage_key` vergibt für erkannte Abneigungsfragen eine spezielle Kennung, sonst eine fortlaufende Dialogkennung. Der Assistant-Text wird im Verlauf gespeichert; `s.quellen` enthält die hierfür verwendeten Auszüge.
- `st.caption` zeigt die Fragennummer; die Schleife mit `st.chat_message` stellt den gesamten Gesprächsverlauf dar. Ein Expander zeigt die verwendeten Dokumentauszüge und den Hinweis auf die rein formale Quellenprüfung.
- Das Formular nimmt Freitext entgegen. Bei einer nichtleeren Antwort wird diese zuerst zum Verlauf hinzugefügt. `moechte_beenden` kann direkt das Ergebnis auslösen; sonst wird die Antwort unter der aktuellen Kennung gespeichert, die Kennung zurückgesetzt und die App neu ausgeführt. `st.stop()` verhindert, dass währenddessen die Ergebnisseite erscheint.
- Im Ergebnisblock zeigt die App Anzahl, Erklärung der Orientierungspunkte und gegebenenfalls einen deutlichen Spitzenwert. Danach folgen alle ausgewählten Studiengänge, Hinweise aus dem Katalog, Balken und eine aufklappbare rechnerische Erklärung.
- Für den ersten Platz kann ein ähnlicher Handbuch- oder Flyerauszug angezeigt werden. `Weiter beraten` setzt einen vorzeitigen Abschluss zurück und entfernt gegebenenfalls die letzte Beenden-Nachricht. `Von vorne beginnen` leert den Sitzungszustand.

## `loader.py` und `themen.py`: ältere Verarbeitung

- `loader.py` importiert `re`, `Counter`, `dataclass`, `Path` und `PdfReader`. `DATEN_ORDNER` und `NAMEN` beschreiben die ältere PDF-Sammlung unter `data/`.
- `MODUL_KOPF` erkennt vermutete Modulüberschriften. `_abschnitt` erstellt Suchmuster für Inhalts- und Lernzielabschnitte; `INHALT` und `LERNZIELE` speichern diese Muster. `UNWICHTIG` erkennt bestimmte Praxis- und Abschlussmodule.
- `Modul` ist eine Datenklasse mit Studiengang, Titel, Inhalt, Quelle und PDF-Seite.
- `lade_pdf` extrahiert Zeilen pro Seite, zählt wiederkehrende Randzeilen und entfernt vermutete Kopf- und Fußzeilen. Anschließend sucht die Funktion in den ersten zehn Zeilen nach Modulüberschriften, sammelt Folgeseiten, filtert ausgeschlossene Titel und extrahiert Inhalte oder Lernziele. Sie speichert bis zu 500 Zeichen und die erste erkannte Seite. Es handelt sich um heuristische Erkennung.
- `lade_alle_module` ruft diese Funktion für PDFs direkt unter `data/` auf. Der `__main__`-Block gibt bei direktem Start Anzahl und ein Beispiel aus. Der aktive Indexaufbau nutzt diesen Loader nicht.
- `themen.py` definiert `THEMEN` mit Beschreibungen, `FRAGE_TEXTE` mit Formulierungen, `DETAILS` mit Folgefragen und `OFFENE_FRAGEN` mit Freitextfragen. Die Einträge sind feste Daten für den alten Frageweg und werden bei Bedarf durch den Finder eingebettet.

## Tests

- `test_finder.py` erzeugt kleine künstliche Vektoren und prüft unter anderem Codebereinigung, ältere Fragen, die Rekonstruktion von Rangbeiträgen, Verneinung, getrennte Dokumentgewichtung, Erfinden und `KI`.
- `test_flyer.py` nutzt eine künstliche Sammlung und prüft Suche, Quellenvielfalt, Metadaten, Abschluss- und Studiengangsfilter.
- `test_beratung.py` verwendet einen künstlichen Modellclient und prüft Verlauf, Fallbacks, Gesprächsphasen, Quellenauswahl, Ausgabelimit und Übergabe der Rangfolge. Ein künstlicher Client belegt nicht, dass ein echtes Sprachmodell die Anweisungen korrekt befolgt.
- `assert` prüft jeweils eine Bedingung; ein Fehlschlag lässt den Test fehlschlagen. Ausführen lassen sich die Tests mit `.venv/bin/pytest -q`, sofern die virtuelle Umgebung vorhanden ist.

## Grenzen und Ansatzpunkte

- Der aktive Ablauf enthält feste Stichwort- und Verneinungsregeln, darunter die Sonderbehandlung für Erfinden. Beliebige indirekte Aussagen werden nicht zuverlässig verstanden.
- Die Sprachmodellantwort und das Embeddingranking erhalten zwar eine gemeinsame Rangfolge, das Modell kann die Anweisung aber ignorieren; die fachliche Übereinstimmung wird nicht automatisch validiert.
- Die Auswahl enthält laut Katalog für Elektro- und Informationstechnik momentan einen Studiengang ohne zugeordnetes Handbuch. Sie bildet die vier gewünschten Varianten nicht getrennt ab.
- `loader.py`, `themen.py` und Teile von `finder.py` sind für die aktuelle Streamlit-Oberfläche nicht erforderlich, werden aber durch Tests beziehungsweise Kompatibilitätswege verwendet. Ein vollständiges Entfernen wäre eine Verhaltens- und Schnittstellenänderung.
