"""Validate complete open-licensed forms and their synthetic annotations."""

import json
from pathlib import Path

import pytest

from evaluation.metrics import group_entities, present, remove_values
from pseudonimizzatore_legale import Config, anonymize
from pseudonimizzatore_legale.text import normalize_quotes, sanitize


CORPUS = Path(__file__).resolve().parents[1] / "evaluation/corpus_documents/modulistica_ccby"
DOCUMENTS = (
    "aifa_accesso_formale", "aifa_accesso_generalizzato", "aifa_dichiarazione_aic",
    "aifa_reazione_paziente", "aifa_reazione_sanitario", "agid_incidenti_eidas_2019",
)


def test_complete_fixture_pairs():
    assert {p.stem for p in CORPUS.glob("*.txt")} == set(DOCUMENTS)
    assert {p.name.removesuffix(".gold.json") for p in CORPUS.glob("*.gold.json")} == set(DOCUMENTS)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_full_document_and_gold(name):
    raw = (CORPUS / f"{name}.txt").read_text(encoding="utf-8")
    gold = json.loads((CORPUS / f"{name}.gold.json").read_text(encoding="utf-8"))
    original = normalize_quotes(sanitize(raw))
    assert gold["source"].startswith("https://")
    assert gold["license"] == "CC-BY-4.0" and gold["license_url"].startswith("https://")
    assert len(gold["source_sha256"]) == 64
    assert len(raw) >= gold["source_extracted_characters"] * 0.95
    group_entities(gold)
    values = remove_values(gold)
    assert values and all(present(value, original) for value in values)

    output, report = anonymize(raw, Config(keep_roles=("giudice",), **gold["config"]))
    identifiers = [v for v in values if gold["shapes"].get(v) in {"cf", "email"}]
    assert identifiers and report.replacements > 0
    assert not [v for v in identifiers if present(v, output)]
