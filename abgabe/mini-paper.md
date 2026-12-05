---
title: "HSD Study-Finder: Studienorientierung mit Retrieval-Augmented Generation und unabhängigen Ähnlichkeitswerten"
author: "Michael Adzase und Luan Jasari"
date: "Entwurf · Advances in Intelligent Systems · Stand: 5. Dezember 2026"
lang: de-DE
---

**Zusammenfassung.** Die Wahl eines Studiengangs erfordert es, persönliche Interessen mit unterschiedlich strukturierten Studieninformationen abzugleichen. Dieser Beitrag stellt einen lokalen Beratungsprototyp für die Hochschule Düsseldorf vor. Er kombiniert die semantische Suche in Studiengangflyern und Modulhandbüchern mit einer dialogischen Antwortgenerierung und einer formalen Prüfung von Quellenangaben. Zusätzlich berechnet ein separates vektorbasiertes Verfahren vorläufige Ähnlichkeiten zwischen Antworten und Modulprofilen. Automatisierte Funktionstests und explorative Einzelszenarien zeigen, dass der Ablauf demonstriert werden kann; eine kontrollierte Bewertung von Retrieval, Faktentreue und Beratungsqualität steht noch aus. Die Ergebnisse erlauben daher keine Aussage über die tatsächliche Wirksamkeit der Studienberatung.

**Schlüsselwörter:** Studienorientierung, Retrieval-Augmented Generation, semantische Suche, Large Language Models, Prüfung von Quellenangaben

# 1. Introduction & Motivation

Studieninteressierte müssen Angebote, Inhalte, Zugangsvoraussetzungen und Berufsperspektiven einordnen, obwohl ihre eigenen Interessen häufig noch unscharf formuliert sind. Informationen liegen in Flyern und Modulhandbüchern mit unterschiedlicher Detailtiefe vor. Ein reines Schlagwortmatching kann dabei verwandte Tätigkeiten übersehen; eine frei generierende KI kann dagegen plausible, aber unbelegte Aussagen erzeugen.

Ausgehend von der Forschungsfrage des Exposés untersucht die Arbeit: **Wie lassen sich ein Sprachmodell, Retrieval-Augmented Generation und Kosinusähnlichkeit für dynamische Studienorientierung und unabhängig berechnete Ähnlichkeitswerte kombinieren, und welche Grenzen zeigen sich dabei?** Ziel ist eine nachvollziehbare technische Demonstration, keine validierte Eignungsdiagnostik oder der Ersatz persönlicher Studienberatung. Der Beitrag beschreibt die Dokumentenpipeline, die Kombination von Retrieval, Dialog und separatem Ähnlichkeitsranking sowie erste funktionale Beobachtungen.

# 2. State of the Art

Retrieval-Augmented Generation (RAG) ergänzt generative Sprachmodelle um extern abgerufene Informationen, die bei der Antworterzeugung als Kontext dienen [1]. Für semantisches Retrieval ermöglichen Sentence-BERT und darauf aufbauende Modelle, Texte als Vektoren zu repräsentieren und über Ähnlichkeiten zu vergleichen [2]. Im Unterschied zum Einprägen einer Dokumentensammlung durch Fine-Tuning kann eine Indexierung bei Änderungen der Quelldokumente erneuert werden. Das garantiert jedoch weder die Auswahl der richtigen Stelle noch eine korrekte Verwendung des Kontexts. Ergänzend behandelt Deep Metric Learning das Erlernen geeigneter Ähnlichkeitsräume [6]. Barz und Denzler untersuchen Kosinus-Loss als Trainingsziel für Klassifikatoren [7]; im Gegensatz dazu trainiert der vorliegende Prototyp kein eigenes Modell mit dieser Loss-Funktion, sondern verwendet vortrainierte Embeddings zur Ähnlichkeitsberechnung.

Für die Bewertung von RAG werden unter anderem Kontextrelevanz, Antwortrelevanz und Belegtreue betrachtet; RAGAS schlägt hierfür automatisierte Metriken vor [3]. Automatische Bewertungen sind kein Ersatz für eine fachliche Referenzbewertung. Insbesondere mehrstufige Gespräche bringen zusätzliche Herausforderungen mit sich, weil die aktuelle Frage von früheren Aussagen und Präferenzänderungen abhängen kann [4]. Der vorliegende Prototyp überträgt diese Bausteine auf Studienorientierung und ergänzt sie um sichtbare Quellen sowie eine explizit vorläufige Rangfolge.

# 3. Method

**Datenaufbereitung.** PDF-Flyer werden seitenweise mit pypdf extrahiert, normalisiert und in überlappende Abschnitte zerlegt. Soweit aus dem Titelbereich erkennbar, erhält jeder Abschnitt Metadaten zu Studiengang, Abschluss, Fachbereich, Rubrik, Datei und PDF-Seite. Fehlende Angaben bleiben unbekannt. Modulhandbücher werden heuristisch nach Modulüberschriften und Inhaltsabschnitten zerlegt; gespeichert werden Titel, Inhalt, Studiengang, Datei und Seite des Modulbeginns. Die Parser erfassen nicht notwendigerweise alle Formate vollständig. Die lokale ChromaDB enthält im untersuchten Datenbankstand 449 Flyerabschnitte und 311 erkannte Module; dies sind Indexeinträge, keine Zahl vollständiger Studiengänge.

**Retrieval und Dialog.** Das mehrsprachige Embedding-Modell `paraphrase-multilingual-MiniLM-L12-v2` [5] erzeugt Vektoren; ChromaDB stellt eine Ähnlichkeitssuche bereit. Die Suche nutzt die letzten bis zu vier inhaltlich brauchbaren Nutzeraussagen. Bei Produktentwicklung werden zusätzliche Suchwörter ergänzt. Die Treffer werden nach Dokument diversifiziert und um verfügbare Profilabschnitte ergänzt. Eine explizite Bachelor- oder Masterauswahl filtert die Flyer; bei offenem Abschluss werden relevante Bachelor-Treffer bevorzugt, ohne Master grundsätzlich auszuschließen. Bei konkreterer Eingrenzung können Modultexte ergänzt werden; ihre Abschlusszuordnung ist nur bei exakter Namensübereinstimmung verfügbar.

Das lokale Ollama-Modell Qwen3:14b formuliert aus Gespräch und abgerufenen Auszügen eine Antwort. Die Anweisung fordert verständliche Orientierung, direkte Beantwortung von Fragen und belegte Aussagen. Nach einem Modellaufruf prüft das Programm rein formal, ob zitierte PDF-Dateien und Seiten im übergebenen Kontext vorkommen. Fehlende oder unbekannte Quellenangaben erzeugen einen Hinweis; die Antwort bleibt sichtbar. Eine inhaltliche Überprüfung der Aussagen findet nicht statt.

**Separates Ranking.** Ein weiteres Verfahren mittelt zentrierte Modulvektoren zu Studiengangsrepräsentationen. Aus erkannten positiven und negativen Teilen der Antworten wird ein Profil gebildet; erkannte negative Aussagen werden mit Faktor 0,5 gewichtet. Die Kosinusähnlichkeit wird über 50 + 50 · cos auf einen Punktwert abgebildet. Zerlegte Antwortbeiträge werden angezeigt. Die Werte werden für Studiengänge einzeln berechnet und müssen sich nicht zu 100 % summieren; dennoch sind sie keine kalibrierten Wahrscheinlichkeiten oder empirisch validierten Kompatibilitätsprozente. Die einfache Verneinungserkennung kann sich irren. Das Ranking wird beim expliziten Abschlussfilter ausgeblendet, da nicht alle Module sicher Bachelor oder Master zugeordnet werden können.

# 4. Results & Evaluation

Die Ergebnisse beziehen sich auf einen lokalen Entwicklungsstand mit nicht committierten Änderungen und der zu diesem Zeitpunkt vorhandenen Datenbank. Am 5. Dezember 2026 liefen **29 automatisierte Tests erfolgreich**. Die Tests prüfen unter anderem PDF-Metadaten, Abschlussfilter, den formalen Quellencheck, Abbrucherkennung und die Rekonstruktion von Rankingbeiträgen. Sie belegen die getesteten Funktionen, nicht die Qualität realer Beratungsgespräche.

Eine ergänzende explorative Retrieval-Prüfung verwendete fünf von den Projektbearbeitenden formulierte Einzelanfragen zu Produktentwicklung, Elektrotechnik, Medieninformatik, Kindheitspädagogik und Umwelttechnik. Pro Frage wurde vorab ein erwarteter Bachelor-Flyer benannt und unter den ersten vier unterschiedlichen ausgewählten Flyern gesucht. Bei allen fünf Fällen war dieser Flyer enthalten (5/5); Auswahl, Fragen und Ergebnisse sind in `eval_retrieval.py` beziehungsweise `eval-retrieval.json` dokumentiert. Die Fälle sind nicht unabhängig annotiert, nicht repräsentativ und lassen keine Schätzung der allgemeinen Trefferquote zu. Das Experiment prüft Dokumentabruf, nicht die Qualität der Antworten.

Explorative Einzeltests einer früheren Implementierung mit zusätzlicher modellbasierter Prüfung zeigten unterschiedliche Ergebnisse: Bei einer Anfrage zu Mathematik und eigener Produktentwicklung wurde unter anderem der Bachelor-Flyer „Maschinenbau – Produktentwicklung“ abgerufen. Bei einer künstlich sehr knappen Quelle erzeugte das Sprachmodell zunächst nicht gedeckte Zusatzinformationen; ein erster modellbasierter Prüfschritt akzeptierte diese fälschlich. Eine verschärfte Prüfung hielt das getestete Beispiel später zurück. Umgekehrt wurden in einem weiteren Einzelfall auch brauchbare Formulierungen zurückgewiesen, sodass Originalauszüge angezeigt wurden. Diese Beobachtungen sind nicht unabhängig annotiert und erlauben keine Fehlerraten oder Modellvergleiche.

Für eine belastbare Evaluation wird ein vorab festgelegter, fachlich annotierter Testsatz mit mehreren Gesprächsverläufen benötigt. Er sollte mindestens Fälle zu Produktentwicklung versus Wirtschaftsingenieurwesen, Bachelor versus Master, unklaren Interessen, ausdrücklichen Abneigungen, fehlenden Quellen und Gesprächsende enthalten. Auf Retrieval-Ebene wären relevante Dokumente und Fundstellen unabhängig zu markieren; daraus ließe sich etwa Recall@k berechnen. Auf Antwort-Ebene sollten zwei fachkundige Personen Belegtreue, Relevanz, Verständlichkeit und unbegründete Aussagen beurteilen; Uneinigkeiten und Abbruchfälle wären zu dokumentieren. Eine ablationsartige Gegenüberstellung des schnellen formalen Checks und einer inhaltlichen Prüfmethode sowie Messungen der Antwortdauer würden Nutzen und Kosten einer zusätzlichen Prüfung sichtbar machen. Diese Evaluation ist geplant und nicht Teil der vorliegenden Ergebnisse.

# 5. Discussion & Limitations

Die technische Trennung zwischen Retrieval, Generierung und Ranking macht einzelne Entscheidungen untersuchbar, löst aber die semantische Unsicherheit nicht auf. Der aktuelle Quellencheck prüft nur Dateinamen und Seitenzahlen, nicht den inhaltlichen Zusammenhang. Eine frühere zusätzliche Prüfung durch dasselbe Modell erwies sich in Einzeltests sowohl als fehlbar als auch als zu restriktiv und verursachte zusätzliche Modellaufrufe. Der Verzicht darauf verkürzt den Ablauf, erhöht aber das Risiko unbelegter Aussagen.

PDF-Extraktion, Satzgrenzen, Metadaten und Modulzuordnung sind heuristisch; gescannte oder anders formatierte Dokumente können fehlen oder falsch zugeordnet werden. Die Datenbank enthält damit keinen garantierten vollständigen Studienvergleich. Die Ranglistenbeiträge erklären nur die implementierte Vektorrechnung, nicht interne Repräsentationen der Modelle. Ein lokaler Modellbetrieb reduziert externe Abhängigkeiten, ist aber keine vollständige Datenschutzanalyse: Ablage, Protokollierung und Umgang mit persönlichen Angaben müssen vor einem produktiven Einsatz geprüft werden. Anders als im Exposé geplant berechnet der Prototyp derzeit keinen Informationsgewinn zur gezielten Auswahl der unterscheidungskräftigsten Frage. Der Dialog verwendet Kontext und Promptvorgaben, die Vorschläge können aber durch die Modellgenerierung variieren. Der Prototyp empfiehlt daher eine weiterführende Prüfung an Originalquellen und gegebenenfalls eine persönliche Beratung.

# 6. Conclusion

Der Prototyp demonstriert, wie HSD-Flyer und Modulhandbücher für eine dialogische Studienorientierung kombiniert werden können. Beobachtet wurden Grenzen einer früheren modellbasierten Quellenprüfung sowie das Risiko, dass formale Quellenangaben allein keinen inhaltlichen Beleg liefern. Der nächste wissenschaftliche Schritt ist ein reproduzierbarer, unabhängig annotierter Vergleich der Abruf- und Antwortqualität; erst danach kann beurteilt werden, welche Art von Quellenprüfung die Beratung tatsächlich verbessert.

# Literatur

[1] P. Lewis et al., „Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks“, *Advances in Neural Information Processing Systems*, Bd. 33, 2020. https://arxiv.org/abs/2005.11401

[2] N. Reimers und I. Gurevych, „Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks“, *EMNLP-IJCNLP*, 2019. https://aclanthology.org/D19-1410/

[3] S. Es et al., „RAGAs: Automated Evaluation of Retrieval Augmented Generation“, *EACL: System Demonstrations*, 2024. https://aclanthology.org/2024.eacl-demo.16/

[4] Y. Katsis et al., „mt RAG: A Multi-Turn Conversational Benchmark for Evaluating Retrieval-Augmented Generation Systems“, *Transactions of the ACL*, 2025. https://aclanthology.org/2025.tacl-1.36/

[5] Sentence Transformers, „paraphrase-multilingual-MiniLM-L12-v2“, Modellkarte. https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

[6] M. Kaya und H. Ş. Bilge, „Deep Metric Learning: A Survey“, *Symmetry*, 11(9), 1066, 2019. https://doi.org/10.3390/sym11091066

[7] B. Barz und J. Denzler, „Deep Learning on Small Datasets without Pre-Training using Cosine Loss“, *WACV*, 2020. https://arxiv.org/abs/1901.09054

**Projekt-Repository:** https://github.com/RyuContradiction/studienberater  
![QR-Code zum Projekt-Repository](repository-qr.png){width=1.5cm}
