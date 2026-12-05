"""Explizite, überprüfbare Dokumentzuordnung für die manuelle Projekt-Auswahl.

Die DAISY-Dokumente tragen unterschiedliche Bezeichnungen und möglicherweise
unterschiedliche Prüfungsstände. Diese Zuordnung ist vorläufig.
"""
from pathlib import Path

MANUELL = Path(__file__).resolve().parent / "datensammlung" / "Manuell"
PROGRAMME = {
    "aia": {"name": "Architektur und Innenarchitektur (B.A.)", "flyer": "HSD_Studiengangflyer_baaia.pdf", "handbuch": "BA AIA Modulhandbuch 28.07.2025.pdf"},
    "bba": {"name": "Business Administration (B.A.)", "flyer": "HSD_Studiengangflyer_bba.pdf", "handbuch": "Modulhandbuch BBA (PO 2024)_Stand_08_2025.pdf"},
    "bmi": {"name": "Medieninformatik (B.Sc.)", "flyer": "HSD_Studiengangflyer_bmi.pdf", "handbuch": "BMI_MHB_PO2025_V1.0.pdf"},
    "bmt": {"name": "Medientechnik (B.Eng.)", "flyer": "HSD_Studiengangflyer_bmt.pdf", "handbuch": "BMT_MHB_PO2025_V1.0.pdf"},
    "btub": {"name": "Ton und Bild (B.Eng.)", "flyer": "HSD_Studiengangflyer_btub.pdf", "handbuch": "Modulhandbuch_BTuB2018.pdf"},
    "daisy": {"name": "Data Science and Artificial Intelligence (DAISY, B.Sc.)", "flyer": "HSD_Studiengangflyer_daisy.pdf", "handbuch": "MHB DAISY 2026 v8.0.pdf", "hinweis": "Flyer und Handbuch tragen unterschiedliche Bezeichnungen; Gültigkeit für PO 2026 prüfen."},
    "beit": {"name": "Elektro- und Informationstechnik (B.Eng.)", "flyer": "HSD_Studiengangflyer_beit.pdf", "handbuch": None, "hinweis": "Ein vollständiges Modulhandbuch fehlt in Manuell."},
}


def genannte_programme(text):
    """Explizite, eindeutige Nennungen in der letzten Nutzerfrage."""
    import re
    aliases = {"aia": ("architektur und innenarchitektur",), "bba": ("business administration", "bba"),
               "bmi": ("medieninformatik", "bmi"), "bmt": ("medientechnik", "bmt"),
               "btub": ("ton und bild",), "daisy": ("daisy", "data science"),
               "beit": ("elektro- und informationstechnik",)}
    return {PROGRAMME[key]["name"] for key, werte in aliases.items()
            if any(re.search(r"(?<!\w)" + re.escape(wert) + r"(?!\w)", text, re.I) for wert in werte)}
