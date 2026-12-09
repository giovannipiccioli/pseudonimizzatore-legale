"""Exercise fictional documents inspired by the remaining source categories."""

import json
from pathlib import Path

import pytest

from evaluation.metrics import group_entities, present, remove_values
from pseudonimizzatore_legale import Config, anonymize
from pseudonimizzatore_legale.text import normalize_quotes, sanitize


CORPUS = Path(__file__).resolve().parents[1] / "evaluation/corpus_documents/sintetici_fonti_2026"
DOCUMENTS = (
    "agcm_guida_concentrazioni", "agcm_rating_variazioni",
    "agenas_accesso_documentale", "agenas_dichiarazione_interessi",
    "agenas_opposizione_accesso", "agenas_riesame_accesso", "arera_mandato_reclamo",
    "arera_reclamo_operatori", "bf_bilancio_esercizio_2024", "bf_collegio_sindacale_2024",
    "bf_relazione_amministratori_2025", "bf_revisione_sostenibilita_2024",
    "consip_collegio_sindacale_2024", "consip_governo_societario_2024", "consip_revisione_2024",
    "edison_remunerazione_2024", "esempio_perizia_conferimento", "garante_call_center",
    "garante_cyberbullismo", "garante_esercizio_diritti", "garante_reclamo",
    "stima_rami_jo_le", "stima_ramo_nuova_saltemi",
)


def test_complete_document_pairs():
    assert {p.stem for p in CORPUS.glob("*.txt")} == set(DOCUMENTS)
    assert {p.name.removesuffix(".gold.json") for p in CORPUS.glob("*.gold.json")} == set(DOCUMENTS)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_synthetic_document_and_identifiers(name):
    raw = (CORPUS / f"{name}.txt").read_text(encoding="utf-8")
    gold = json.loads((CORPUS / f"{name}.gold.json").read_text(encoding="utf-8"))
    original = normalize_quotes(sanitize(raw))
    assert gold["source"].startswith("https://") and len(gold["source_sha256"]) == 64
    assert "not an extract" in gold["note"]
    group_entities(gold)
    values = remove_values(gold)
    assert all(present(v, original) for v in values + gold["must_keep"])

    output, report = anonymize(raw, Config(keep_roles=("giudice",), **gold["config"]))
    identifiers = [v for v in values if gold["shapes"].get(v) in {"cf", "email"}]
    assert len(identifiers) == 4 and report.replacements > 0
    assert not [v for v in identifiers if present(v, output)]
