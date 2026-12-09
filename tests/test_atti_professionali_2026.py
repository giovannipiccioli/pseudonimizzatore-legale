"""Exercise the complete professional documents and public-body forms.

The gold records deliberately include name-detection misses; the scorer measures
them instead of making them a condition for accepting the corpus.
"""

import json
from pathlib import Path

import pytest

from evaluation.metrics import group_entities, present, remove_values
from pseudonimizzatore_legale import Config, anonymize
from pseudonimizzatore_legale.text import normalize_quotes, sanitize


CORPUS = Path(__file__).resolve().parents[1] / "evaluation/corpus_documents/atti_professionali_2026"
DOCUMENTS = (
    "ader_rateizzazione_persona", "ader_rateizzazione_proroga", "ader_rateizzazione_societa",
    "ammortamento_assegni", "antiriciclaggio_persona_fisica", "antiriciclaggio_persona_giuridica",
    "atto_citazione_unipa", "contratto_appalto_comunale", "contratto_servizio_azienda_comune",
    "lazio_accesso_civico", "mediazione_adesione", "mediazione_congiunta", "mediazione_domanda",
    "memoria_difensiva_tar_codacons", "osservazioni_pvc_societa", "relazione_ctu_brescia",
    "relazione_ctu_lamezia", "ricorso_tributario_societa", "rimborso_dogane",
    "roma_accettazione_eredita", "roma_acquisto_immobile", "roma_adesione_ricorso",
    "roma_amministratore_giudiziario", "roma_camera_domanda", "roma_camera_procura",
    "roma_eredita_minore", "roma_persone_giuridiche", "roma_registro_imprese",
    "roma_rinuncia_eredita", "roma_vendita_immobile", "sardegna_gratuito_patrocinio",
    "sardegna_mandato_mediazione", "sardegna_ulteriore_invitato", "sardegna_ulteriore_istante",
    "verbale_assemblea_acea",
)


def test_document_and_gold_pairs_are_complete():
    assert {p.stem for p in CORPUS.glob("*.txt")} == set(DOCUMENTS)
    assert {p.name.removesuffix(".gold.json") for p in CORPUS.glob("*.gold.json")} == set(DOCUMENTS)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_full_document_and_annotated_identifiers(name):
    raw = (CORPUS / f"{name}.txt").read_text(encoding="utf-8")
    gold = json.loads((CORPUS / f"{name}.gold.json").read_text(encoding="utf-8"))
    original = normalize_quotes(sanitize(raw))
    assert gold["source"].startswith("https://")
    assert len(gold["source_sha256"]) == 64
    if gold.get("fixture_mode") == "synthetic":
        assert "not an extract" in gold["note"]
    else:
        assert len(raw) >= gold["source_extracted_characters"] * 0.95
    group_entities(gold)
    values = remove_values(gold)
    assert values and all(present(value, original) for value in values)

    output, report = anonymize(raw, Config(keep_roles=("giudice",), **gold["config"]))
    codes = [value for value in values if gold["shapes"].get(value) == "cf"]
    assert not [value for value in codes if present(value, output)]
    if codes:
        assert report.replacements > 0
