---
title: "HSD Study-Finder: Dokumentengestützte Studienorientierung mit Sprachmodell und semantischem Ranking"
author: "Michael Adzase und Luan Jasari"
date: "Advances in Intelligent Systems · Entwurf, 6. Dezember 2026"
lang: de-DE
fontsize: 10pt
geometry: margin=2cm
---

**Zusammenfassung.** Studieninteressierte müssen eigene, oft unklare Interessen mit Informationen verschiedener Studiengänge abgleichen. Dieser Beitrag untersucht einen Prototyp, der ausgewählte Studiengangflyer und Modulhandbücher semantisch durchsucht, eine lokale dialogische Sprachmodellantwort erzeugt und ein separat berechnetes Ähnlichkeitsranking erläutert. Im aktuellen Entwicklungsstand sind sieben Bachelorstudiengänge im Katalog; für sechs ist ein Handbuch zugeordnet. 42 automatisierte Tests bestanden. In sieben selbst formulierten, nicht unabhängig annotierten Einzelanfragen enthielten die jeweils drei ausgewählten Flyer den vorher festgelegten Zielflyer (7/7). Dieses explorative Ergebnis belegt weder Beratungsqualität noch allgemeine Trefferwahrscheinlichkeit. Eine Prüfung der inhaltlichen Belegtreue und eine Nutzendenstudie stehen aus.

**Schlüsselwörter:** Studienorientierung, Retrieval-Augmented Generation, Embeddings, Kosinusähnlichkeit, Erklärbarkeit

## 1. Introduction & Motivation

Studiengangbeschreibungen unterscheiden sich hinsichtlich Sprache und Detailtiefe: Flyer vermitteln einen Überblick, während Modulhandbücher Inhalte genauer darstellen. Für Personen ohne Fachvorwissen kann es schwierig sein, eine vage Vorstellung wie den Wunsch, technische Lösungen zu entwickeln, mit diesen Dokumenten abzugleichen. Ein frei generierendes Sprachmodell kann dabei plausibel formulieren, ohne dass seine Aussagen durch ein Dokument gedeckt sind.

Das Exposé [1] formuliert die Frage, wie Sprachmodell, Retrieval-Augmented Generation (RAG) und Kosinusähnlichkeit für dynamische Fragen und unabhängige Studiengangswerte verbunden werden können. Daraus leiten wir die **Arbeitshypothese** ab: Eine semantische Suche in zwei unterschiedlich detaillierten Dokumenttypen kann zu freien Interessen passende Dokumente bereitstellen und so eine quellenbezogene Orientierung unterstützen. Zusätzlich sollen rechnerisch getrennte Ähnlichkeitswerte mehrere gleichzeitige Studienideen zulassen. Untersucht wird hier die technische Machbarkeit anhand von Funktionstests und einer kleinen Retrieval-Stichprobe; die Hypothese zur Beratungsqualität wird nicht kausal überprüft. Das System ist ein Prototyp und keine Eignungsdiagnostik.

## 2. State of the Art

RAG verbindet ein generatives Modell mit extern abgerufenen Dokumenten [2]. Dadurch kann projektspezifisches Wissen zur Laufzeit eingebracht werden, ohne das Sprachmodell auf den Dokumenten neu zu trainieren. Sentence-BERT berechnet Textrepräsentationen, die sich über Vektorähnlichkeit vergleichen lassen [3]. Ein Treffer oder Zitat garantiert jedoch nicht, dass die generierte Aussage durch die Quelle gedeckt ist. Für eine differenzierte Evaluation schlagen Es et al. unter anderem die getrennte Betrachtung von Abrufqualität, Antwortrelevanz und Belegtreue vor [4].

Die Vorlesung behandelt Embeddingräume, Softmax-Klassifikation und Cosine Loss [5, Folien 47–55]. Im Unterschied zum dort diskutierten Training wird hier **kein eigener Klassifikator mit Cosine Loss trainiert**: Ein vortrainiertes Textmodell liefert Embeddings; Kosinusähnlichkeit dient anschließend als feste Rankingregel. Softmax ist für die gewählte unabhängige Darstellung nicht erforderlich. Daraus folgt jedoch nicht, dass Softmax grundsätzlich für Studienberatung ungeeignet wäre oder die Werte ohne Softmax kalibrierte Wahrscheinlichkeiten wären.

## 3. Method

**Dokumente und Index.** `katalog.py` ordnet sieben ausgewählte Bachelorangebote explizit einem Flyer und, sofern vorhanden, einem Handbuch zu. Für Elektro- und Informationstechnik ist kein Handbuch zugeordnet; Varianten werden derzeit nicht einzeln modelliert. Die Zuordnung der DAISY-Dokumente ist laut Katalog zu prüfen. `build_db.py` extrahiert PDF-Text mit pypdf. Flyer werden seitenweise in überlappende Abschnitte von bis zu 900 Zeichen bei einer Schrittweite von 700 Zeichen zerlegt. Handbuchseiten werden nach Ausschluss der ersten beiden und sehr kurzer Seiten in Abschnitte von bis zu 1100 Zeichen bei 900 Zeichen Schrittweite zerlegt; je Seite werden höchstens die ersten 4500 Zeichen berücksichtigt. Gespeichert werden unter anderem Text, Dokumenttyp, Studiengang, Dateiname und PDF-Seite. Der lokal vorgefundene Index enthält 75 Flyer- und 2219 Handbuchabschnitte; dies sind keine Modulzahlen und keine Aussage über Vollständigkeit.

**Retrieval und Dialog.** Das vortrainierte mehrsprachige Modell `paraphrase-multilingual-MiniLM-L12-v2` [6] kodiert die Abschnitte; ChromaDB speichert getrennte Flyer- und Handbuchsammlungen. Für die Flyersuche werden bis zu vier als inhaltlich brauchbar erkannte Nutzernachrichten zusammengeführt. Bei bestimmten Erfindungs- und Produktbegriffen werden feste Suchwörter ergänzt. Die Treffer werden auf die gewählten Studiengänge und Bachelorabschluss gefiltert und auf verschiedene Quelldateien verteilt; zusätzlich kann je Quelle ein Profilabschnitt ergänzt werden. Ein regulärer Ausdruck oder eine spätere Gesprächsphase steuert, wann ähnliche Handbuchauszüge hinzukommen. Das Modell entscheidet diesen Abruf nicht selbst.

Ein über Ollama lokal aufgerufenes Sprachmodell, standardmäßig `qwen3:14b`, erhält Gesprächsverlauf, Instruktionen, Dokumentauszüge und gegebenenfalls das berechnete Ranking. In der anfänglichen Orientierungsphase soll es fachübergreifende Tätigkeiten anbieten; konkrete Fragen sollen zuerst beantwortet werden. Die Rangliste wird im Prompt als vorläufige Grundlage vorgegeben, aber nicht technisch erzwungen. Dateiname und Seitenzahl zitierter PDF-Quellen werden mit dem übergebenen Kontext abgeglichen. Dieser formale Check prüft nicht, ob die Aussage aus der Quelle folgt.

**Ranking und Erklärung.** Die Dokumentvektoren werden um ihren globalen Mittelwert zentriert und normiert. Pro Studiengang wird für jeden vorhandenen Dokumenttyp ein normierter Mittelwert gebildet; deren normierter Mittelwert ist der Studiengangsvektor. Dadurch haben Flyer und Handbuch bei beidseitiger Verfügbarkeit gleiches Typgewicht. Nutzeraussagen werden heuristisch geteilt, eingebettet und nach erkannten positiven und negativen Anteilen gemittelt. Negative Beiträge werden mit Faktor 0,5 gewichtet; die Summe wird zum Profilvektor normiert. Für Profil *p* und Studiengangsvektor *c* berechnet der Prototyp `50 + 50 · cos(p,c)` und begrenzt den Wert auf 0 bis 100. Sichtbare additive Antwortbeiträge erklären diese Rechnung, nicht die innere Entscheidung des Sprachmodells. Die Werte sind Orientierungspunkte und keine kalibrierten Wahrscheinlichkeiten.

## 4. Results & Evaluation

**Funktionale Prüfung.** Am 6. Dezember 2026 bestanden im lokalen Entwicklungsstand 42 automatisierte Tests. Sie prüfen unter anderem die Dokumentfilterung, Dialogzustände, Rankingbeiträge und formale Zitatprüfung. Da viele Tests künstliche Daten beziehungsweise Modellantworten verwenden, folgt daraus keine Aussage über die Beratungsqualität in echten Gesprächen.

**Exploratives Retrieval.** Für jeden der sieben Katalogeinträge wurde eine kurze Anfrage formuliert und ein Zielflyer vorab festgelegt. Mit dem aktuellen lokalen Flyerindex und `limit=3` wurde geprüft, ob dieser Flyer unter den drei unterschiedlichen ausgewählten Dateien vorkommt. In allen sieben Beispielen war er enthalten; bei Medieninformatik stand er an zweiter Stelle. `abgabe/eval_manuell.py` und `abgabe/eval-manuell.json` dokumentieren Anfragen, Reihenfolge und Treffer. Die sieben Fälle sind sehr klein, teils sprachlich nah an den Zielthemen und nicht unabhängig annotiert. Weitere Profilabschnitte derselben Dateien sind möglich; geprüft wird das Vorkommen unterschiedlicher Dateinamen, nicht die Qualität einzelner Textstellen. Das Ergebnis ist damit ein Machbarkeitsindikator, keine verallgemeinerbare Recall-Schätzung. Das frühere 5/5-Ergebnis des vorhandenen Papers verwendete einen anderen, breiteren Index und wird nicht auf diesen Stand übertragen.

Die technische Teilhypothese, dass sich bei diesen Beispielen passende vorher benannte Dateien abrufen lassen, ist damit für diese Fälle unterstützt. Ob die ausgewählten Stellen tatsächlich ausreichen, um Antworten zu belegen, ob das Ranking Studieninteressen angemessen abbildet und ob der Dialog bei der Entscheidung hilft, wurde nicht untersucht. Antwortdauer, inhaltliche Fehlerraten und ein Vergleich mit Alternativen wurden nicht gemessen.

## 5. Discussion & Limitations

Die Ergebnisse zeigen eine ausführbare Pipeline, aber keine validierte Studienberatung. Der Katalog ist klein und unvollständig; unterschiedliche Prüfungsordnungen und Elektro-Varianten sind nicht abgedeckt. PDF-Extraktion und feste Abschnittsgrenzen können wichtige Inhalte oder Zusammenhänge verlieren. Eine Quellenangabe kann formal gültig sein und dennoch eine falsche Aussage stützen. Trennwörter, Negationen und die spezielle Ergänzung für „Erfinden“ können Interessen fehlinterpretieren. Die generierte Empfehlung kann trotz Prompt von der rechnerischen Rangfolge abweichen; zugleich erklären die angezeigten Beiträge nur das Ranking, nicht die Modellinferenz.

Als nächste Untersuchung sollte ein vorab festgelegter, fachlich unabhängig annotierter Testsatz mehrdeutige Interessen, Abneigungen, fehlende Dokumente und Gesprächsverläufe umfassen. Für Retrieval wären relevante Dateien und Stellen zu markieren und etwa Recall@k auszuweisen. Fachkundige Bewertende sollten zusätzlich Belegtreue, Verständlichkeit und Empfehlungsqualität beurteilen; Latenz und Abbruchfälle wären separat zu messen. Ein Vergleich mit einer einfachen Stichwortsuche sowie eine Ablation ohne Handbücher könnten den Beitrag der Komponenten untersuchen. Ohne solche Vergleiche lässt sich die Arbeitshypothese zur tatsächlichen Beratungswirkung nicht bestätigen.

## 6. Conclusion

Der Prototyp kombiniert ausgewählte HSD-Dokumente, lokale Sprachmodellgenerierung und ein getrenntes semantisches Ranking. Funktionstests und sieben explorative Abruffälle zeigen, dass einzelne Bestandteile auf dem untersuchten Stand funktionieren. Inhaltliche Richtigkeit, Wirkung auf Studienentscheidungen und Modellgeschwindigkeit bleiben offen. Die Vorlesungseinordnung macht deutlich, dass die verwendete Kosinusregel keine trainierte Cosine-Loss-Methode und keine Eignungswahrscheinlichkeit darstellt.

**KI-Unterstützung.** Dieser Entwurf wurde mit Unterstützung des KI-Codingassistenten Codex anhand des Projektcodes, des vorhandenen Papers und der Vorlesungsunterlagen formuliert und redaktionell bearbeitet. Die Autor*innen müssen Aussagen, Quellen und den Umfang der KI-Nutzung vor der Abgabe eigenständig prüfen und gemäß den Vorgaben der Lehrveranstaltung kenntlich machen [5, Folie 10].

## Literatur

[1] M. Adzase und L. Jasari, „HSD Study-Finder – Ein LLM-gesteuerter, probabilistischer Studiengangs-Akinator“, Projektexposé, 2026.

[2] P. Lewis et al., „Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks“, *NeurIPS*, 2020. https://arxiv.org/abs/2005.11401

[3] N. Reimers und I. Gurevych, „Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks“, *EMNLP-IJCNLP*, 2019. https://aclanthology.org/D19-1410/

[4] S. Es et al., „RAGAs: Automated Evaluation of Retrieval Augmented Generation“, *EACL: System Demonstrations*, 2024. https://aclanthology.org/2024.eacl-demo.16/

[5] D. Müller, *Advances in Artificial Intelligence*, Vorlesungsfolien, Hochschule Düsseldorf, 2025, PDF-Seiten 10 und 47–55.

[6] Sentence Transformers, „paraphrase-multilingual-MiniLM-L12-v2“, Modellkarte. https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

**Projekt-Repository:** https://github.com/RyuContradiction/studienberater

![QR-Code zum Projekt-Repository](repository-qr.png){width=1.2cm}
