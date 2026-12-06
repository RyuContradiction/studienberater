# HSD Studiengang-Akinator

Nach einer festen Einstiegsfrage formuliert Ollama die Folgefragen neu aus dem bisherigen Dialog und passenden Studieninhalten. Drei ergänzende offene Fragen zu Erfahrung, Abneigung und Berufsvorstellung bleiben fest vorgegeben.

## Starten

\`\`\`bash
pip install -r requirements.txt
python build_db.py
ollama pull llama3
ollama serve
streamlit run app.py
\`\`\`

Der lokale ChromaDB-Index enthält zwei Collections. Die Folgefragen-Suche fragt zuerst die kompakten Studiengang-Flyer ab. Nur wenn dort kein passender Treffer gefunden wird, greift sie auf die Modulhandbücher zurück. Diese bleiben die fachliche Basis der Ergebnisrangfolge. Nach Änderungen an PDFs oder Loader muss die Datenbank neu aufgebaut werden.

Ollama formuliert die Fragen aus Dialog und Fundstellen. Python prüft Wiederholungen und berechnet Profil und Rangfolge. Likes wirken positiv, Abneigungen und Verneinungen negativ. Jede Frage zeigt nur ein Antwortformat. Ergebnisse erscheinen spätestens nach zwölf Antworten; Fit-Werte sind unabhängig und werden nicht auf 100 Prozent summiert. Wenn Ollama nicht erreichbar ist, zeigt die App einen Hinweis und lässt das vorzeitige Ergebnis weiterhin zu.

## Dateien

- \`loader.py\`: PDF-Text bereinigen, Module und Flyer-Chunks laden.
- \`build_db.py\`: getrennte Flyer- und Modulhandbuch-Indizes erstellen.
- \`themen.py\`: Einstiegsfrage und drei feste Freitextfragen.
- \`finder.py\`: Retrieval, Ollama-Fragen, Profil und Ranking.
- \`app.py\`: Streamlit-Oberfläche.
