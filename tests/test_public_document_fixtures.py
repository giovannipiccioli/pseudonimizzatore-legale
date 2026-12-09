"""Exercise the complete, source-derived non-judgment documents.

The gold files deliberately record known leaks as well as successes; the scorer is
the place to measure all of them. These tests enforce the fiscal-code coverage that
currently works and check that fixture annotations still describe their inputs.
"""

import json
from pathlib import Path

import pytest

from evaluation.metrics import group_entities, present, remove_values
from pseudonimizzatore_legale import Config, anonymize
from pseudonimizzatore_legale.text import normalize_quotes, sanitize


CORPUS = Path(__file__).resolve().parents[1] / "evaluation/corpus_documents/documenti_pubblici"
DOCUMENTS = (
    "atto_costitutivo_statuto",
    "comparsa_civile_modello",
    "istanza_autotutela",
    "istanza_autotutela_amaro",
    "istanza_autotutela_docx",
    "istanza_autotutela_fiscale_estratto",
    "locazione_abitativa",
    "locazione_non_abitativa",
    "memoria_sportiva_vademecum",
    "ricorso_tar_anac",
    "ricorso_tributario_modello",
    "visura_esempio_danea",
)


def test_source_document_pairs_are_present():
    assert {p.stem for p in CORPUS.glob("*.txt")} == set(DOCUMENTS)
    assert {p.name.removesuffix(".gold.json") for p in CORPUS.glob("*.gold.json")} == set(DOCUMENTS)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_complete_document_and_gold(name):
    raw = (CORPUS / f"{name}.txt").read_text(encoding="utf-8")
    gold = json.loads((CORPUS / f"{name}.gold.json").read_text(encoding="utf-8"))
    original = normalize_quotes(sanitize(raw))

    assert len(raw) >= 1_000
    assert gold["source"].startswith("https://")
    group_entities(gold)  # Reject empty groups and conflicting identity assignments.
    values = remove_values(gold)
    assert values
    assert all(present(value, original) for value in values + gold["must_keep"])

    # All twelve texts have at least one annotated fictional codice fiscale. Check
    # every occurrence, rather than assuming a successful report implies removal.
    fiscal_codes = [value for value in values if gold["shapes"].get(value) == "cf"]
    assert fiscal_codes
    output, report = anonymize(raw, Config(keep_roles=("giudice",), **gold["config"]))
    assert report.replacements > 0
    assert not [value for value in fiscal_codes if present(value, output)]
