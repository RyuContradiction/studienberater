import streamlit as st
from finder import ANTWORTEN, MAX_FRAGEN, Finder, erklaere, ohne_codes

st.set_page_config(page_title="HSD Studiengang-Akinator", page_icon="🎓", layout="centered")
st.title("🎓 HSD Studiengang-Akinator")

@st.cache_resource
def lade_finder():
    return Finder.aus_datenbank()

@st.cache_data
def erklaerung(modul):
    return erklaere(modul)

finder = lade_finder()
s = st.session_state
if s.get("version") != 9:
    s.clear()
    s.version = 9
    s.antworten, s.fragen, s.fertig, s.frage_key, s.ollama_status, s.frage_begruendung, s.abschluss_grund = {}, {}, False, None, "", "", ""
profil = finder.profile(s.antworten, s.fragen)
rang = finder.ranking(profil)
auto_ende, abschluss_grund = finder.abschluss(profil, s.antworten)
fertig = s.fertig or auto_ende
if fertig:
    s.abschluss_grund = s.abschluss_grund or abschluss_grund
    st.sidebar.subheader("Übereinstimmung")
    for name, score in rang[:5]:
        st.sidebar.write(f"**{name}** · {score:.0f} %")
        st.sidebar.progress(score / 100)
elif len(s.antworten) >= 3 and st.sidebar.button("Ergebnis jetzt anzeigen"):
    s.fertig = True
    s.abschluss_grund = "Du hast das Ergebnis angefordert. " + abschluss_grund
    st.rerun()

if not fertig:
    if s.frage_key is None and not s.ollama_status:
        with st.spinner("Antwort gespeichert. Flyer werden durchsucht und die nächste Frage wird erstellt ..."):
            s.frage_key, s.frage, s.frage_typ, s.frage_quelle, s.ollama_status, s.frage_begruendung = finder.next_question(s.antworten, s.fragen)
    if s.frage_key is None and not s.ollama_status:
        s.fertig, s.abschluss_grund = True, s.frage_begruendung
        st.rerun()
    if s.frage_key is None:
        st.error("Die Folgefrage konnte nicht erstellt werden. Deine Antworten bleiben erhalten; du kannst es erneut versuchen oder das Ergebnis ansehen.")
        st.caption(s.ollama_status)
        with st.form("ollama_fallback", clear_on_submit=True):
            nachtrag = st.text_area("Wenn keine Folgefrage erstellt werden kann, ergänze hier ein weiteres Interesse.")
            if st.form_submit_button("Mit eigenem Thema fortfahren") and nachtrag.strip():
                key = f"fallback|{len(s.antworten)}"
                s.antworten[key], s.fragen[key] = nachtrag, "Eigenes Interesse ergänzen"
                s.frage_key, s.ollama_status = None, ""
                st.rerun()
        links, rechts = st.columns(2)
        if links.button("Frage erneut versuchen", use_container_width=True):
            s.ollama_status = ""
            st.rerun()
        if rechts.button("Ergebnis jetzt anzeigen", use_container_width=True):
            s.fertig = True
            s.abschluss_grund = "Du hast das Ergebnis angefordert. " + abschluss_grund
            st.rerun()
        st.stop()
    st.caption(f"Frage {len(s.antworten) + 1} von höchstens {MAX_FRAGEN}")
    if s.ollama_status: st.caption(s.ollama_status)
    st.subheader(ohne_codes(s.frage))
    with st.expander("Wie und warum entstand diese Frage?"):
        st.markdown(ohne_codes(s.frage_begruendung))
    if s.frage_typ == "text":
        with st.form(f"freitext_{len(s.antworten)}", clear_on_submit=True):
            text = st.text_area("Erzähl kurz mit eigenen Worten")
            if st.form_submit_button("Weiter") and text.strip():
                s.antworten[s.frage_key] = text
                s.fragen[s.frage_key] = s.frage
                s.frage_key, s.ollama_status = None, ""
                st.rerun()
    else:
        for col, (label, value) in zip(st.columns(5), ANTWORTEN.items()):
            if col.button(label, use_container_width=True):
                s.antworten[s.frage_key] = value
                s.fragen[s.frage_key] = s.frage
                s.frage_key, s.ollama_status = None, ""
                st.rerun()
    st.stop()

st.subheader(f"📊 Dein Ergebnis nach {len(s.antworten)} Fragen")
st.info(s.abschluss_grund)
if len(rang) > 1 and rang[0][1] - rang[1][1] >= 30:
    st.success(f"Am besten passt **{rang[0][0]}** zu dir.")
for name, score in rang[:5]:
    st.markdown(f"**{name}** – {score:.0f} % Übereinstimmung")
    st.progress(score / 100)
if rang and any(profil):
    modul = finder.bestes_modul(rang[0][0], profil)
    if modul:
        st.caption("Im Studium findest du dazu zum Beispiel:")
        text = erklaerung(modul)
        if text:
            st.write(text)
if st.button("🔄 Von vorne beginnen"):
    s.clear()
    st.rerun()
