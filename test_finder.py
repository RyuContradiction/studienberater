import numpy as np
import finder as F
from loader import UNWICHTIG


def finder():
    module = [{"studiengang": "Test", "titel": "Modul", "inhalt": ""}]
    return F.Finder(np.ones((1, 12)), module, lambda _: np.ones(12))


def test_codes_are_removed():
    assert F.ohne_codes("D1.3: Code (D1.4) BMI 03: Test") == "Code Test"
    assert F.ohne_codes("Vertiefung Akustik") == "Akustik"


def test_electives_are_kept_but_practice_and_final_semesters_are_removed():
    assert UNWICHTIG.search("Praxissemester") and UNWICHTIG.search("Abschlusssemester")
    assert not UNWICHTIG.search("Wahlpflichtmodul 3") and not UNWICHTIG.search("Wahlmodul Gestaltung")


def test_first_question_is_text_only():
    key, question, kind, _ = finder().next_question(np.zeros(12), {})
    assert key == "interessen" and kind == "text" and "interessierst" in question.lower()


def test_broad_question_asks_about_interest():
    _, question, kind, _ = finder().next_question(np.zeros(12), {"interessen": "Kunst"})
    assert kind == "buttons" and question.startswith("Interessierst du dich dafür")


def test_open_questions_are_not_repeated():
    f = finder()
    answers = {"interessen": "Kunst", "thema|Mathematik": 1, "thema|Cybersecurity": 0,
               "thema|Programmierung": 0, "thema|Daten und KI": 0}
    key, _, kind, _ = f.next_question(np.zeros(12), answers)
    assert key == "offen|erfahrung" and kind == "text"
    answers[key] = "Ich mag kreative Projekte."
    assert f.next_question(np.zeros(12), answers)[0] != key


def test_score_contributions_reconstruct_ranking_and_change_with_answer():
    modules = [{"studiengang": "A", "titel": "A", "inhalt": ""},
               {"studiengang": "B", "titel": "B", "inhalt": ""}]
    vectors = np.array([[2., 0.], [0., 2.]])
    def embed(text):
        if "Kunst" in text:
            return np.array([3., 0.])
        if "Technik" in text:
            return np.array([0., 3.])
        return np.array([1., 1.])
    f = F.Finder(vectors, modules, embed)
    answers = {"dialog|0": "Kunst"}
    score = dict(f.ranking(f.profile(answers)))["A"]
    contributions = f.erklaerung_ranking("A", answers)
    assert np.isclose(score, np.clip(50 + sum(x[1] for x in contributions), 0, 100))
    other = {"dialog|0": "Technik"}
    assert dict(f.ranking(f.profile(other)))["A"] < score


def test_negation_is_shown_as_original_input():
    f = finder()
    assert f.signale({"dialog|0": "Ich mag nicht Mathe"})[0][0] == "Ich mag nicht Mathe"
    assert f.signale({"dialog|0": "Ich mag nicht Mathe"})[0][2] == -1


def test_conversation_controls_do_not_affect_interest_profile():
    f = finder()
    assert f.signale({"dialog|0": "gib mir die kompatibilitätsergebnisse"}) == []
    assert f.signale({"dialog|0": "ich bin dann hier fertig"}) == []


def test_not_only_is_not_automatically_negative():
    f = finder()
    assert f.signale({"dialog|0": "nicht nur Theorie"})[0][2] > 0


def test_source_types_are_balanced_even_when_one_has_many_pages():
    module = [{"studiengang":"A", "typ":"flyer"}, {"studiengang":"A", "typ":"handbuch"}, {"studiengang":"A", "typ":"handbuch"}, {"studiengang":"B", "typ":"flyer"}]
    vectors = np.array([[2., 0.], [0., 2.], [0., 2.], [-1., -1.]])
    f = F.Finder(vectors, module, lambda _: np.zeros(2))
    flyer = f.V[0]
    manual = f.V[1]
    assert np.allclose(f.centroids["A"], F.normiere(flyer + manual))


def test_invention_is_expanded_as_a_hypothesis_but_negatives_are_not():
    seen = []
    f = F.Finder([[1., 0.], [0., 1.]], [{"studiengang":"A"},{"studiengang":"B"}], lambda text: seen.append(text) or np.array([1., 0.]))
    f.signale({"1":"Ich möchte Erfinder werden"})
    assert "digitale Lösungen" in seen[-1]
    f.signale({"1":"Ich möchte nicht erfinden"})
    assert "digitale Lösungen" not in seen[-1]
    f.signale({"1":"Ich will Medikamente erfinden"})
    assert "digitale Lösungen" not in seen[-1]


def test_short_ki_answer_contributes_to_profile():
    f = finder()
    assert f.signale({"1":"KI"})[0][0] == "KI"
