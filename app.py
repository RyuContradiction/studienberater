import streamlit as st
from finder import MAX_FRAGEN, Finder, ohne_codes
from beratung import gespraechsphase, modul_kontext, naechste_nachricht, studiengaenge_gewuenscht, moechte_beenden, braucht_handbuch, orientierung_noetig
from flyer import FLYER_SAMMLUNG, flyer_kontext
from katalog import PROGRAMME, genannte_programme
from finder import DB_PFAD
import chromadb

st.set_page_config(page_title="HSD Studiengang-Akinator", page_icon="🎓", layout="centered")
st.title("🎓 HSD Studiengang-Akinator")


@st.cache_resource
def lade_finder():
    return Finder.aus_datenbank()


namen = [p["name"] for p in PROGRAMME.values()]
auswahl = st.sidebar.multiselect("Studiengänge", namen, default=namen, help="Die Auswahl begrenzt Suche und Ergebnis auf diese Studiengänge.")
if not auswahl:
    st.warning("Bitte wähle mindestens einen Studiengang aus.")
    st.stop()
st.sidebar.caption("Nur die manuell ausgewählten Bachelor-Dokumente werden berücksichtigt.")
abschluss = "Bachelor"
finder = lade_finder()
s = st.session_state
if s.get("version") != 5:
    s.clear()
    s.version = 5
    s.antworten, s.fertig, s.frage_key = {}, False, None
    s.verlauf = []
if s.get("gewaehlte_studiengaenge") != auswahl:
    if s.get("frage_key") is not None and s.verlauf and s.verlauf[-1]["role"] == "assistant":
        s.verlauf.pop()
        s.frage_key = None
    s.gewaehlte_studiengaenge = list(auswahl)
# Beiträge nur bei geänderten Antworten und nur in dieser Sitzung speichern.
if s.get("profil_cache_antworten") != s.antworten:
    s.profil_beitraege = finder.profil_beitraege(s.antworten)
    s.profil_cache_antworten = dict(s.antworten)
profil = finder.profile(s.antworten, beitraege=s.profil_beitraege)
rang = [(name, score) for name, score in finder.ranking(profil) if name in auswahl]
phase = gespraechsphase(s.antworten, profil)
letzte_nutzerfrage = next((m["content"] for m in reversed(s.verlauf) if m["role"] == "user"), "")
studiengaenge = studiengaenge_gewuenscht(s.verlauf) or bool(genannte_programme(letzte_nutzerfrage) & set(auswahl))
orientierungsphase = orientierung_noetig(s.verlauf, studiengaenge)
fertig = s.fertig or len(s.antworten) >= MAX_FRAGEN
def zeige_begruendung(name):
    beitraege = finder.erklaerung_ranking(name, s.antworten, beitraege=s.profil_beitraege)
    if beitraege:
        st.caption("Einfluss der erkannten Antwortteile auf den Ähnlichkeitswert:")
        for text, wert in sorted(beitraege, key=lambda x: abs(x[1]), reverse=True)[:5]:
            st.write(f"„{text}“: {wert:+.1f} Punkte")
        if any("erfind" in text.lower() for text, _ in beitraege):
            st.caption("‚Erfinden‘ wurde als mögliche Richtung um digitale Lösungen und intelligente Systeme ergänzt; das ist eine Annahme, keine bestätigte Vorliebe.")
    modul = finder.bestes_modul(name, profil) if any(profil) else None
    if modul:
        st.caption(f"Thematisch ähnlicher Auszug: {modul['quelle']}, Seite {modul['seite']}")
        if modul.get("inhalt"):
            st.write(modul["inhalt"][:350] + ("…" if len(modul["inhalt"]) > 350 else ""))
    st.caption("Die Punkte beschreiben den rechnerischen Einfluss, keine vom Sprachmodell erzeugte Begründung. Text und Verneinungen können falsch verstanden werden.")


if any(profil) and (fertig or (bool(s.verlauf) and not orientierungsphase)):
    st.sidebar.subheader("Vorläufige Studienideen")
    st.sidebar.caption("Vorläufige Ähnlichkeit aus den ausgewählten Flyern und vorhandenen Handbüchern; keine Eignungswahrscheinlichkeit.")
    for name, score in rang[:3]:
        st.sidebar.write(f"**{name}** · {score:.0f} Punkte")
        with st.sidebar.expander(f"Warum {name}?"):
            zeige_begruendung(name)
if not fertig and len(s.antworten) >= 1 and st.sidebar.button("Ergebnis jetzt anzeigen"):
    s.fertig = True
    st.rerun()

if not fertig:
    if s.frage_key is None:
        flyertexte, modultexte, flyer_hinweis = "", "", ""
        letzte_frage = next((m["content"] for m in reversed(s.verlauf) if m["role"] == "user"), "")
        genannt = genannte_programme(letzte_frage) & set(auswahl)
        prioritaet = list(genannt) if genannt else ([name for name, _ in rang[:3]] if not orientierungsphase and any(profil) else None)
        if s.verlauf:
            try:
                sammlung = chromadb.PersistentClient(path=DB_PFAD).get_collection(FLYER_SAMMLUNG)
                flyertexte = flyer_kontext(sammlung, finder.embed, s.verlauf, limit=3, abschluss=abschluss, erlaubte_programme=set(auswahl), bevorzugte_programme=prioritaet)
                if not flyertexte:
                    raise ValueError("Flyersammlung ist leer")
            except Exception:
                flyer_hinweis = "Flyer sind noch nicht verfügbar. Bitte die Datenbank mit `python build_db.py` neu erstellen."
        if braucht_handbuch(s.verlauf, phase):
            modultexte = modul_kontext(finder, profil, erlaubte_programme=genannt or set(auswahl))
        kandidaten = "\n".join(f"{name}: {score:.0f} Punkte" for name, score in rang) if any(profil) and not orientierungsphase else ""
        s.frage, s.ollama_status = naechste_nachricht(s.verlauf, flyertexte=flyertexte, modultexte=modultexte, phase=phase, kandidaten=kandidaten, studiengaenge_erlaubt=studiengaenge, abschluss=abschluss, quellen_erforderlich=not orientierungsphase)
        s.ollama_status = " ".join(filter(None, (flyer_hinweis, s.ollama_status)))
        s.frage_key = ("offen|abneigung" if any(w in s.frage.lower() for w in ("vermeiden", "nicht machen", "nicht gefallen")) and "offen|abneigung" not in s.antworten else f"dialog|{len(s.antworten)}")
        s.verlauf.append({"role": "assistant", "content": s.frage})
        s.quellen = "\n\n".join(filter(None, (flyertexte, modultexte)))
    st.caption(f"Frage {len(s.antworten) + 1} von höchstens {MAX_FRAGEN}")
    for nachricht in s.verlauf:
        with st.chat_message(nachricht["role"]):
            st.write(nachricht["content"])
    if s.get("quellen"):
        st.caption("KI-Antworten können Fehler enthalten. Quellenangaben werden formal, nicht inhaltlich geprüft.")
        with st.expander("Verwendete Dokumentauszüge anzeigen"):
            st.caption("Die Quellenangaben werden formal geprüft; ob die Aussagen inhaltlich stimmen, wird nicht automatisch überprüft.")
            st.write(s.quellen)
    if s.ollama_status:
        st.warning(s.ollama_status)
    with st.form(f"freitext_{len(s.antworten)}", clear_on_submit=True):
        text = st.text_area("Deine Antwort", placeholder="Schreib einfach, was dir dazu einfällt …")
        if st.form_submit_button("Weiter") and text.strip():
            s.verlauf.append({"role": "user", "content": text.strip()})
            if moechte_beenden(text):
                s.frage_key = None
                s.fertig = True
                st.rerun()
            s.antworten[s.frage_key] = text.strip()
            s.frage_key = None
            st.rerun()
    st.stop()

st.subheader(f"📊 Dein Ergebnis nach {len(s.antworten)} Fragen")
st.caption("Die Punkte zeigen eine grobe Ähnlichkeit anhand deiner Antworten, der Flyer und vorhandenen Handbücher, keine Eignungswahrscheinlichkeit.")
if len(rang) > 1 and rang[0][1] - rang[1][1] >= 30:
    st.info(f"**{rang[0][0]}** zeigt die höchste Ähnlichkeit zu deinen Antworten.")
for name, score in rang:
    st.markdown(f"**{name}** – {score:.0f} Orientierungspunkte")
    daten = next((p for p in PROGRAMME.values() if p["name"] == name), {})
    if daten.get("hinweis"):
        st.caption(daten["hinweis"])
    st.progress(score / 100)
    if any(profil):
        with st.expander(f"Wie kommt {name} zustande?"):
            zeige_begruendung(name)
if rang and any(profil):
    modul = finder.bestes_modul(rang[0][0], profil)
    if modul:
        st.caption(f"Beispiel aus {modul['quelle']}, Seite {modul['seite']}")
        if modul.get("inhalt"):
            st.write(modul["inhalt"])
if s.fertig and len(s.antworten) < MAX_FRAGEN:
    if st.button("Weiter beraten"):
        if s.verlauf and s.verlauf[-1]["role"] == "user" and moechte_beenden(s.verlauf[-1]["content"]):
            s.verlauf.pop()
        s.fertig = False
        st.rerun()
if st.button("🔄 Von vorne beginnen"):
    s.clear()
    st.rerun()
