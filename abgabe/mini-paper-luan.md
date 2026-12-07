---
title: "HSD Study-Finder 2.0: Adaptiver Studiengangs-Akinator auf Basis semantischer Modul-Embeddings"
author: "Luan Jasari und Michael Adzase"
date: "Advances in Intelligent Systems · Entwurf, 6. Dezember 2026"
lang: de-DE
fontsize: 10pt
---

**Zusammenfassung.** Dieser Beitrag beschreibt einen Prototyp zur Studienorientierung, der Freitext und fünfstufige Antworten mit Textrepräsentationen aus Modulhandbüchern vergleicht. Ein lokales Sprachmodell formuliert aus abgerufenen Dokumentabschnitten dynamische Folgefragen; das Ranking berechnet ein separates Vektorverfahren. Das System zentriert Dokumentvektoren, kombiniert positive und negative Antwortsignale nach einem Rocchio-artigen Schema und zeigt unabhängige Ähnlichkeitswerte an. Die Implementierung wird anhand des Branches `Luan` (Commit `187ecda`) analysiert und dem Poster gegenübergestellt. Von fünf vorhandenen automatisierten Tests bestanden zwei; drei schlagen wegen einer veralteten Funktionsschnittstelle fehl. Eine empirische Bewertung der Empfehlungsqualität, der Wirkung der Zentrierung oder der Beratungsqualität liegt nicht vor. Die angezeigten Prozentwerte sind keine nachgewiesenen Eignungswahrscheinlichkeiten.

**Schlüsselwörter:** Studienorientierung, Embeddings, Kosinusähnlichkeit, Rocchio, Retrieval-Augmented Generation, Erklärbarkeit

## 1. Introduction & Motivation

Studieninteressierte müssen ihre Interessen mit umfangreichen und fachsprachlichen Studienganginformationen abgleichen. Verwandte Studiengänge teilen sich zudem Grundlagen, was eine Unterscheidung anhand einzelner Begriffe erschweren kann. Das Poster [1] skizziert hierfür einen Akinator-ähnlichen Dialog, der schrittweise Interessen und Abneigungen erfragt und mit Modulinhalten vergleicht. Statt das Ranking allein einem generativen Modell zu überlassen, berechnet der Prototyp es aus Embeddings und einer expliziten Profilregel.

Die aus Poster und Exposé [2] abgeleitete Forschungsfrage lautet: **Wie lässt sich ein adaptiver Dialog gestalten, der freie Interessen und Abneigungen mit Studiengangdokumenten abgleicht und ein getrennt berechnetes Ranking bereitstellt?** Die Arbeitshypothese ist, dass zentrierte Modul-Embeddings und getrennt gewichtete positive und negative Signale eine unterscheidbare, teilweise nachvollziehbare Orientierung ermöglichen. Dieser Beitrag dokumentiert die Implementierung und ihre Grenzen; ob das Verfahren verlässlich zwischen Angeboten unterscheidet oder Menschen bei der Studienwahl hilft, wurde bislang nicht empirisch nachgewiesen.

## 2. State of the Art

Sentence-BERT ermöglicht den Vergleich semantischer Textrepräsentationen mittels Ähnlichkeitsmaßen [3]. Retrieval-Augmented Generation (RAG) ergänzt generative Sprachmodelle um extern abgerufene Informationen [4]. Der hiesige Prototyp nutzt dieses Prinzip hauptsächlich, um Folgefragen anhand von Dokumentauszügen zu formulieren; er implementiert kein gemeinsames Training von Retriever und Generator. Beim Rocchio-Verfahren wird ein Anfragevektor anhand relevanter und nicht relevanter Rückmeldungen angepasst [5]. Der Prototyp übernimmt die Grundidee positiver und negativer Rückmeldungen, verwendet aber ein eigenes, normiertes Profil ohne expliziten ursprünglichen Anfragevektor.

Die Vorlesung behandelt Embeddingräume, Softmax-Klassifikation und Cosine Loss [6]. Anders als beim dort behandelten Training wird hier kein Klassifikator mit Cosine Loss trainiert: Das System verwendet ein vortrainiertes Textmodell und berechnet anschließend Kosinusähnlichkeiten. Die getrennte Anzeige der Werte ist eine Darstellungs- und Rankingentscheidung; sie begründet weder Kalibrierung noch statistische Unabhängigkeit der Studiengänge.

## 3. Method

**Datenaufbereitung.** `loader.py` durchsucht `data/` nach Dateien mit `_Modulhandbuch` im Namen und `datensammlung/flyer/` nach `_Flyer`. Der Parser entfernt häufige Randzeilen, sucht Modulüberschriften in den ersten zehn Zeilen einer Seite und extrahiert heuristisch Lehrinhalte oder Lernziele. Praxis- und Abschlussabschnitte sowie zu kurze Inhalte werden anhand fester Regeln übersprungen; Modulinhalte werden auf 500 Zeichen begrenzt. Studiengangnamen werden aus Dateinamen abgeleitet. Flyer werden in überlappende Abschnitte von maximal etwa 500 Zeichen zerlegt. `build_db.py` kodiert Texte mit `paraphrase-multilingual-MiniLM-L12-v2` [7] und speichert Flyer und Module in separaten ChromaDB-Sammlungen. Der Korpus wird nicht im Code auf die vier im Poster hervorgehobenen Medien- und DAISY-Studiengänge begrenzt; der tatsächliche Umfang hängt von passenden lokalen Dateien und dem aufgebauten Index ab.

**Dialog und Retrieval.** Eine feste Freitextfrage eröffnet die Beratung. Danach berechnet `finder.py` aus den Antworten eine Rangfolge und übergibt die zwei aktuell führenden Studiengänge als Kandidaten für die Dokumentensuche. Der Code sucht **zuerst in Modulhandbüchern**, anschließend ersatzweise in Flyern; bei einem akzeptierten Treffer wird die erste passende Quelle verwendet. Das widerspricht der aktuellen README, die die umgekehrte Reihenfolge beschreibt. Ein Grenzwert für den Chroma-Abstand begrenzt die Treffer; eine Prüfung ihrer fachlichen Relevanz ist damit nicht gewährleistet.

Das lokale Ollama-Modell, standardmäßig `llama3:latest`, soll eine Frage und eine kurze Begründung als JSON formulieren. Die Anweisung bevorzugt konkrete Tätigkeiten, die Kandidaten unterscheiden könnten. Python prüft unter anderem Länge, bestimmte Formulierungen sowie Ähnlichkeit zu früheren Fragen; maximal drei Generierungsversuche sind vorgesehen. Scheitern sie ohne Ausnahme, wird eine Vergleichsfrage aus erkannten Themen oder Kandidatennamen gebildet. Bei einer Ausnahme zeigt die Oberfläche einen Fehler und erlaubt erneuten Versuch, eine zusätzliche Freitextantwort oder das Ergebnis. Die erzeugte Begründung erläutert das beabsichtigte Fragesignal, ist aber keine verifizierte Erklärung der internen Modellentscheidung.

**Profil und Ranking.** Für Modulvektoren *v* und ihren globalen Mittelwert *μ* bildet das Verfahren zunächst *v′ = norm(v − μ)*. Pro Studiengang wird der Mittelwert seiner zentrierten Modulvektoren normiert. Wenn für einen Studiengang keine Module vorhanden sind, können Flyer-Vektoren als Ersatz dienen. Freitext wird regelbasiert in Teile zerlegt; erkannte Verneinungen und Antworten auf eine entsprechend markierte Abneigungsfrage werden negativ gewichtet. Bei Antwortknöpfen dient der Text der zugehörigen Frage als Vektor und die Antwort als Gewicht zwischen −1 und +1. Das Profil lautet `p = norm(1,0 · mean(positive Signale) − 0,5 · mean(negative Signale))`. Für den normierten Studiengangsvektor *c* berechnet das System `50 + 50 · p·c`, begrenzt auf 0 bis 100. Bei leerem Profil werden null Punkte ausgegeben. Die Oberfläche bezeichnet die Werte als Prozent; mangels Kalibrierung sind sie als heuristische Ähnlichkeitswerte zu interpretieren.

**Abschluss und Erklärung.** Das Ergebnis kann in der Oberfläche ab drei Antworten angefordert werden. Der aktuelle Code beendet automatisch ab fünf Antworten, wenn der erste Wert mindestens 72 und der Abstand zum zweiten mindestens 15 Punkte beträgt; spätestens nach 14 Antworten wird beendet. Die App zeigt die Rangfolge, eine textliche Abschlussbegründung und optional eine von Ollama formulierte kurze Erklärung zum ähnlichsten Modul des führenden Studiengangs. Für die Textzusammenfassung findet keine inhaltliche Quellenprüfung statt.

## 4. Results & Evaluation

Eine statische Analyse des Commits `187ecda` zeigt, dass Dokumentenaufbereitung, getrennte Vektorsammlungen, generierte Folgefragen und das explizite Profilverfahren implementiert sind. Für diesen Beitrag wurde die auf `Luan` versionierte Testdatei in einem isolierten temporären Verzeichnis mit der vorhandenen Python-Umgebung ausgeführt: **2 Tests bestanden, 3 schlugen fehl**. Die beiden bestandenen Tests prüfen Codebereinigung beziehungsweise einen Teil des Ausschlussmusters. Die drei fehlgeschlagenen Tests rufen `next_question` mit einem NumPy-Array statt mit dem inzwischen erwarteten Antwortwörterbuch auf; sie prüfen daher eine veraltete Schnittstelle und lassen keine unmittelbare Aussage über die Qualität des aktuellen Dialogs zu. Ein vollständiger End-to-End-Lauf mit neu aufgebautem Index und Ollama wurde für diesen Entwurf nicht durchgeführt.

Das Poster nennt vier Fokusstudiengänge, einen Abschluss ab Frage 8 und behauptet, die Zentrierung löse einen „Überall-100-%-Bias“ [1]. Der aktuelle Branch verarbeitet hingegen alle Dateien, die den Loader-Mustern entsprechen, und verwendet die oben genannten Grenzen fünf und 14. Eine kontrollierte Auswertung, welche die behauptete Wirkung der Zentrierung oder den Vergleich zu einer früheren Version belegt, liegt in den gesichteten Unterlagen nicht vor. Auch das vorherige Paper-Ergebnis zu sieben Flyern und die 42 Tests betreffen den anderen Branch und werden hier nicht übernommen.

## 5. Discussion & Limitations

Die Trennung von generierter Frage und rechnerischem Ranking ermöglicht es, einzelne Verarbeitungsschritte zu inspizieren. Dennoch ist das Ergebnis von vortrainierten Embeddings und heuristischer Vorverarbeitung abhängig. Die Zerlegung an Bindewörtern und einfache Negationsregeln können komplexe oder doppelte Verneinungen falsch deuten. Ein positiver und ein negativer Durchschnitt werden getrennt gebildet; daraus folgt nicht, dass individuelle Interessen in allen Situationen angemessen gewichtet werden. Bei fehlenden Modulen basiert ein Studiengangsvektor auf Flyern, während andere auf Modulen beruhen. Unterschiedliche Datenbasis, PDF-Erkennung und Dateinamen können das Ranking zusätzlich verzerren.

Die frühe Auswahl der zwei führenden Kandidaten kann weitere Möglichkeiten aus dem Fokus der Fragegenerierung drängen. Das Sprachmodell kann Dokumente falsch interpretieren oder eine irreführende Begründung generieren; die technischen Prüfungen kontrollieren weder die inhaltliche Richtigkeit noch die Neutralität vollständig. Die maximal drei Modellaufrufe und das Timeout können die Interaktion verlangsamen; Latenz wurde nicht gemessen. Weder Prozentdarstellung noch 72-Punkte-Schwelle sind anhand von Eignungsdaten kalibriert.

Für die weitere Evaluation sollten zuerst die Tests an die aktuelle Schnittstelle angepasst und ein reproduzierbarer Indexaufbau dokumentiert werden. Ein fachlich annotierter Datensatz mit mehrdeutigen Interessen, verneinten Aussagen und mehreren plausiblen Studiengängen könnte Retrieval und Ranking getrennt untersuchen. Eine Ablation mit und ohne Zentrierung und Negationsverarbeitung sowie ein Vergleich mit Stichwortsuche würden zeigen, ob die einzelnen Schritte tatsächlich helfen. Eine Nutzendenstudie könnte Verständlichkeit, erlebte Nützlichkeit und Antwortdauer erheben; sie ist geplant, nicht durchgeführt.

## 6. Conclusion

Der HSD Study-Finder kombiniert im untersuchten Branch ein Rocchio-artiges Interessenprofil mit semantischen Dokumentrepräsentationen und lokal generierten Folgefragen. Die Umsetzung macht die explizite Rankingregel nachvollziehbar, aber nicht die vollständige Modellentscheidung. Die gesichteten Funktionstests sind teilweise veraltet; empirische Aussagen über Trennschärfe und Beratungswirkung bleiben offen. Vor einer Präsentation sollten Poster, Dokumentenstand und tatsächliche Implementierung aufeinander abgestimmt werden.

**KI-Unterstützung.** Dieser Entwurf wurde mit Unterstützung des KI-Codingassistenten Codex anhand von Poster, Exposé, Projektcode und Vorlesungsunterlagen formuliert. Die Autor*innen sollten Inhalt, Quellen und Umfang der KI-Nutzung vor der Abgabe eigenständig prüfen und gemäß Lehrveranstaltungsvorgaben offenlegen [6, PDF-Seite 10].

## Literatur

[1] L. Jasari und M. Adzase, „HSD Study-Finder 2.0: Adaptiver Studiengangs-Akinator auf Basis semantischer Modul-Embeddings“, Posterentwurf, 2026, `abgabe/KI-CON Poster – HSD Study-Finder 2.0.pdf`.

[2] M. Adzase und L. Jasari, „HSD Study-Finder – Ein LLM-gesteuerter, probabilistischer Studiengangs-Akinator“, Projektexposé, 2026.

[3] N. Reimers und I. Gurevych, „Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks“, EMNLP-IJCNLP, 2019. https://aclanthology.org/D19-1410/

[4] P. Lewis et al., „Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks“, NeurIPS, 2020. https://arxiv.org/abs/2005.11401

[5] J. J. Rocchio, „Relevance Feedback“, *Information Storage and Retrieval Report ISR-9*, Cornell University, 1965. https://sigir.org/files/museum/pub-08/XXIII-1.pdf

[6] D. Müller, *Advances in Artificial Intelligence*, Vorlesungsfolien, Hochschule Düsseldorf, 2025, PDF-Seiten 10 und 47–55.

[7] Sentence Transformers, „paraphrase-multilingual-MiniLM-L12-v2“, Modellkarte. https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

**Projekt-Repository:** https://github.com/RyuContradiction/studienberater

![QR-Code zum Projekt-Repository](repository-qr.png){width=1.2cm}
