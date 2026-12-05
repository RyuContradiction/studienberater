from flyer import flyer_kontext


class Sammlung:
    def __init__(self):
        self.embedding = None

    def count(self):
        return 2

    def get(self, include):
        return {"documents": ["Medien gestalten", "Software entwickeln"],
                "metadatas": [{"quelle": "a.pdf", "seite": 1}, {"quelle": "b.pdf", "seite": 2}]}

    def query(self, query_embeddings, n_results, include):
        self.embedding = query_embeddings
        return {"documents": [["Software entwickeln"]],
                "metadatas": [[{"quelle": "b.pdf", "seite": 2}]]}


def test_initial_context_includes_different_sources():
    kontext = flyer_kontext(Sammlung(), lambda x: [1, 0], [])
    assert "a.pdf" in kontext and "b.pdf" in kontext


def test_later_context_uses_answers_for_search():
    sammlung = Sammlung()
    verlauf = [{"role": "user", "content": "Ich mag Programmieren"}]
    kontext = flyer_kontext(sammlung, lambda x: [1, 0] if "Programmieren" in x else [0, 1], verlauf)
    assert sammlung.embedding == [[1.0, 0.0]]
    assert "Software entwickeln" in kontext


def test_selection_includes_multiple_sources():
    class Mehrere(Sammlung):
        def count(self):
            return 3
        def query(self, query_embeddings, n_results, include):
            return {"documents": [["Profil A", "Berufsfelder A", "Profil B"]],
                    "metadatas": [[{"quelle": "a.pdf", "seite": 1}, {"quelle": "a.pdf", "seite": 2}, {"quelle": "b.pdf", "seite": 1}]]}
    kontext = flyer_kontext(Mehrere(), lambda x: [1, 0], [{"role": "user", "content": "Elektronik"}], limit=2)
    assert "Profil A" in kontext and "Profil B" in kontext


def test_flyer_metadata_distinguishes_bachelor_and_master():
    from pathlib import Path
    from flyer import lade_flyer, FLYER_ORDNER
    bachelor = lade_flyer(FLYER_ORDNER / "HSD_Studiengangflyer_bwim.pdf")
    master = lade_flyer(FLYER_ORDNER / "HSD_Studiengangflyer_makd.pdf")
    assert bachelor[0].abschluss == "Bachelor"
    assert "Wirtschaftsingenieurwesen" in bachelor[0].studiengang
    assert "Maschinenbau" in bachelor[0].fachbereich
    assert any(x.abschnitt.lower() == "berufsfelder" for x in bachelor)
    assert master[0].abschluss == "Master"


def test_filter_excludes_other_or_unknown_degrees():
    class Mixed(Sammlung):
        def count(self): return 3
        def query(self, query_embeddings, n_results, include):
            return {"documents": [["Bachelor Inhalt", "Master Inhalt", "Unbekannter Inhalt"]],
                    "metadatas": [[{"quelle": "b.pdf", "seite": 1, "abschluss": "Bachelor"},
                                   {"quelle": "m.pdf", "seite": 1, "abschluss": "Master"},
                                   {"quelle": "u.pdf", "seite": 1}]]}
    result = flyer_kontext(Mixed(), lambda x: [1, 0], [{"role": "user", "content": "Produktentwicklung"}], abschluss="Bachelor")
    assert "Bachelor Inhalt" in result and "Master Inhalt" not in result and "Unbekannter Inhalt" not in result


def test_module_assignment_requires_exact_program_and_degree():
    from flyer import passende_modulprogramme
    class Daten:
        def get(self, include):
            return {"metadatas": [{"studiengang":"Medieninformatik", "abschluss":"Bachelor"},
                                  {"studiengang":"Maschinenbau", "abschluss":"Master"}]}
    module = [{"studiengang":"Medieninformatik (B.Sc.)"}, {"studiengang":"Maschinenbau"}, {"studiengang":"Modulhandbuch_123"}]
    assert passende_modulprogramme(Daten(), module, "Bachelor") == {"Medieninformatik (B.Sc.)"}


def test_open_degree_prioritises_bachelor_but_explicit_master_is_respected():
    class Mixed(Sammlung):
        def count(self): return 2
        def query(self, query_embeddings, n_results, include):
            return {"documents": [["Master Quelle", "Bachelor Quelle"]],
                    "metadatas": [[{"quelle": "m.pdf", "seite": 1, "abschluss": "Master"},
                                   {"quelle": "b.pdf", "seite": 1, "abschluss": "Bachelor"}]]}
    collection = Mixed()
    v = [{"role": "user", "content": "Ich mag Wissenschaft"}]
    result = flyer_kontext(collection, lambda x: [1, 0], v, limit=1)
    assert "b.pdf" in result and "m.pdf" not in result
    v[0]["content"] = "Ich suche einen Master"
    result = flyer_kontext(collection, lambda x: [1, 0], v, limit=1)
    assert "m.pdf" in result


def test_program_filter_limits_retrieval_and_results():
    class Mixed(Sammlung):
        def count(self): return 2
        def query(self, query_embeddings, n_results, include):
            return {"documents": [["Medien", "Technik"]],
                    "metadatas": [[{"quelle": "a.pdf", "seite": 1, "abschluss": "Bachelor", "studiengang": "A"},
                                   {"quelle": "b.pdf", "seite": 1, "abschluss": "Bachelor", "studiengang": "B"}]]}
    result = flyer_kontext(Mixed(), lambda x: [1, 0], [{"role": "user", "content": "Technik"}], erlaubte_programme={"B"})
    assert "b.pdf" in result and "a.pdf" not in result
