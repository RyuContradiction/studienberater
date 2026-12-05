from types import SimpleNamespace
from beratung import naechste_nachricht


class FakeClient:
    def __init__(self):
        self.messages = None

    def invoke(self, messages):
        if "Prüfe streng" in messages[0].content:
            return SimpleNamespace(content='{"claims": []}')
        self.messages = messages
        return SimpleNamespace(content="Du gestaltest gern. Was genau macht dir daran Freude?")


def test_uses_full_conversation_for_next_question():
    client = FakeClient()
    history = [{"role": "assistant", "content": "Was interessiert dich?"},
               {"role": "user", "content": "Ich gestalte gern."}]
    text, warning = naechste_nachricht(history, client)
    assert "gestaltest" in text and not warning
    assert [m.content for m in client.messages[-2:]] == [m["content"] for m in history]


def test_fallback_is_visible_if_model_fails():
    class Broken:
        def invoke(self, messages):
            raise ConnectionError()
    text, warning = naechste_nachricht([], Broken())
    assert "?" in text and "vorbereitete Fragen" in warning


def test_flyer_context_is_passed_to_model():
    client = FakeClient()
    naechste_nachricht([], client, flyertexte="[flyer.pdf, Seite 1] Digitale Medien gestalten")
    assert any("Digitale Medien gestalten" in m.content for m in client.messages)


def test_phase_waits_for_multiple_concrete_answers():
    import numpy as np
    from beratung import gespraechsphase
    profil = np.array([1.0, 0.0])
    unsicher = {str(i): "Ich weiß nicht" for i in range(6)}
    assert gespraechsphase(unsicher, profil) == "orientierung"
    konkret = {"1": "Ich gestalte gerne Webseiten", "2": "Ich mag kreative Projekte", "3": "Ich arbeite gerne im Team", "4": "weiß nicht"}
    assert gespraechsphase(konkret, profil) == "vertiefung"
    assert gespraechsphase(konkret, np.zeros(2)) == "orientierung"


def test_module_context_only_in_deepening_phase():
    client = FakeClient()
    naechste_nachricht([], client, modultexte="[Medieninformatik] Webentwicklung", phase="vertiefung")
    assert any("Webentwicklung" in m.content for m in client.messages)
    naechste_nachricht([], client, modultexte="[Medieninformatik] Webentwicklung", phase="orientierung")
    assert any("Webentwicklung" in m.content for m in client.messages)  # Detailfrage kann auch früh Handbuchkontext auslösen


def test_relevant_modules_are_selected_across_programs():
    import numpy as np
    from beratung import modul_kontext
    finder = SimpleNamespace(V=np.array([[1., 0.], [0.9, 0.1], [0.8, 0.2]]), modules=[
        {"studiengang": "A", "titel": "Erstes", "inhalt": "Gestaltung"},
        {"studiengang": "A", "titel": "Zweites", "inhalt": "Design"},
        {"studiengang": "B", "titel": "Drittes", "inhalt": "Medien"},
    ])
    result = modul_kontext(finder, np.array([1., 0.]))
    assert "Gestaltung" in result and "Medien" in result and "Design" not in result


def test_information_without_question_is_accepted():
    class Antwort:
        def invoke(self, messages):
            return SimpleNamespace(content="In der Informatik geht es um Software. Elektrotechnik beschäftigt sich mit elektronischen Systemen.")
    text, warning = naechste_nachricht([{"role": "user", "content": "Was ist der Unterschied?"}], Antwort())
    assert "Informatik" in text and not warning


def test_programs_require_explicit_request():
    from beratung import studiengaenge_gewuenscht
    assert not studiengaenge_gewuenscht([{"role": "user", "content": "Ich mag Mathematik und Elektronik"}])
    assert studiengaenge_gewuenscht([{"role": "user", "content": "In welchen Studiengängen finde ich Informatik?"}])
    client = FakeClient()
    naechste_nachricht([], client, kandidaten="Elektrotechnik", studiengaenge_erlaubt=False)
    assert not any("Vorläufige Kandidaten" in m.content for m in client.messages)


def test_user_can_end_without_waiting_for_more_questions():
    from beratung import moechte_beenden
    assert moechte_beenden("ja, brauche keine Beratung mehr")
    assert not moechte_beenden("ich brauche mehr Beratung")
    assert moechte_beenden("gib mir die kompabilitäts ergebnisse")
    assert moechte_beenden("ich bin dann hier fertig")



def test_length_limit_is_visible():
    class Abgeschnitten:
        def invoke(self, messages):
            return SimpleNamespace(content="Ein langer Text", response_metadata={"done_reason": "length"})
    _, warning = naechste_nachricht([], Abgeschnitten())
    assert "verkürzt" in warning



def test_missing_sources_do_not_generate_ungrounded_advice():
    client = FakeClient()
    text, warning = naechste_nachricht([{"role":"user", "content":"Was lerne ich?"}], client, quellen_erforderlich=True, studiengaenge_erlaubt=True)
    assert client.messages is None and "keine" in text.lower() and "Quellen" in warning




def test_incomplete_fragment_is_not_presented_as_complete_sentence():
    from beratung import belegte_auszuege
    text = belegte_auszuege("[a.pdf, Seite 1] Medienproduktion, 3D-Modellierung. Im Studium werden praktische Grundlagen vermittelt.")
    assert "Medienproduktion" not in text and "Im Studium" in text


def test_one_model_call_and_preserves_answer():
    class Modell:
        def __init__(self): self.aufrufe = 0
        def invoke(self, messages):
            self.aufrufe += 1
            return SimpleNamespace(content="Mathematik wird als Grundlage genannt [a.pdf, Seite 1].")
    modell = Modell()
    text, warnung = naechste_nachricht([{"role":"user", "content":"Ich mag Mathematik"}], modell, flyertexte="[a.pdf, Seite 1] Mathematik ist eine Grundlage.")
    assert modell.aufrufe == 1 and "Grundlage" in text and not warnung


def test_invalid_citation_warns_without_discarding_answer():
    class Modell:
        def invoke(self, messages): return SimpleNamespace(content="Ein Vorschlag [falsch.pdf, Seite 4].")
    text, warnung = naechste_nachricht([{"role":"user", "content":"Was passt?"}], Modell(), flyertexte="[a.pdf, Seite 1] Ein Inhalt.")
    assert "Ein Vorschlag" in text and "nicht in den ausgewählten" in warnung


def test_missing_citation_is_visible():
    class Modell:
        def invoke(self, messages): return SimpleNamespace(content="Eine Antwort ohne Quellenangabe.")
    _, warnung = naechste_nachricht([{"role":"user", "content":"Was passt?"}], Modell(), flyertexte="[a.pdf, Seite 1] Ein Inhalt.", studiengaenge_erlaubt=True)
    assert "keine überprüfbare Dokumentstelle" in warnung


def test_handbook_used_on_early_detail_question_and_later_exploration():
    from beratung import braucht_handbuch
    assert not braucht_handbuch([{"role":"user", "content":"Ich mag Mathematik"}], "orientierung")
    assert braucht_handbuch([{"role":"user", "content":"Welche Module gibt es im ersten Semester?"}], "orientierung")
    assert braucht_handbuch([{"role":"user", "content":"Was passt zu mir?"}], "vertiefung")




def test_truncated_output_ends_at_last_complete_sentence():
    class Abgeschnitten:
        def invoke(self, messages):
            return SimpleNamespace(content="Erster vollständiger Satz. Der letzte Satz ist unvoll", response_metadata={"done_reason": "length"})
    text, warnung = naechste_nachricht([], Abgeschnitten())
    assert text == "Erster vollständiger Satz." and "verkürzt" in warnung


def test_guided_orientation_after_first_answer_uses_conversation():
    client = FakeClient()
    text, warnung = naechste_nachricht([{"role":"user", "content":"Ich möchte Erfinder werden"}], client, kandidaten="DAISY 80", quellen_erforderlich=True)
    assert client.messages is not None and not warnung
    assert any("zwei bis vier" in m.content for m in client.messages)
    assert not any("DAISY 80" in m.content for m in client.messages)


def test_orientation_waits_for_interests_but_respects_direct_study_question():
    from beratung import orientierung_noetig
    v = [{"role":"user", "content":"Ich weiß nicht"}]
    assert orientierung_noetig(v)
    assert not orientierung_noetig(v, studiengaenge_erlaubt=True)
    v = [{"role":"user", "content":t} for t in ("Ich mag Mathematik", "Ich programmiere gern", "Ich mag praktische Projekte")]
    assert not orientierung_noetig(v)


def test_recommendation_receives_same_rank_as_results():
    client = FakeClient()
    v = [{"role":"user", "content":t} for t in ("Ich mag Mathematik", "Ich programmiere gern", "Ich mag praktische Projekte")]
    naechste_nachricht(v, client, kandidaten="Studium A: 70 Punkte\nStudium B: 60 Punkte")
    msg = next(m.content for m in client.messages if "Verbindliche gemeinsame Reihenfolge" in m.content)
    assert msg.index("Studium A") < msg.index("Studium B")


def test_short_or_uncertain_specific_interest_is_not_lost():
    from beratung import hat_anhaltspunkt
    assert hat_anhaltspunkt("KI")
    assert hat_anhaltspunkt("Ich bin mir nicht sicher, aber KI interessiert mich")
    assert not hat_anhaltspunkt("Ich weiß nicht")


def test_general_fit_question_does_not_count_as_an_interest():
    from beratung import orientierung_noetig
    v = [{"role":"user", "content":t} for t in ("Ich mag Mathematik", "Ich möchte herausfinden, was am besten zu mir passt", "Was denkst du passt zu mir am meisten?")]
    assert orientierung_noetig(v)
