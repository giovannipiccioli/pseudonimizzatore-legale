"""Exercise complete public-body forms with synthetic data in their fields.

The paired gold records all annotated leaks, including known failures. The
document scorer measures those failures; this test pins the fiscal-code coverage
that already works and checks that every annotation still matches its source text.
"""

import json
from pathlib import Path

import pytest

from evaluation.metrics import group_entities, present, remove_values
from pseudonimizzatore_legale import Config, anonymize
from pseudonimizzatore_legale.text import normalize_quotes, sanitize


CORPUS = Path(__file__).resolve().parents[1] / "evaluation/corpus_documents/modulistica_enti"
DOCUMENTS = (
    "ade_aa5_cf_ente",
    "ade_aa9_iva",
    "ade_accredito_rimborsi",
    "ade_addebito_locazioni",
    "ade_f24",
    "ade_rli",
    "ader_sl1_sospensione",
    "camcom_bologna_copie_atti",
    "giustizia_patrocinio_milano",
    "giustizia_patrocinio_venezia",
    "inps_pensione_cittadinanza",
    "inps_red_est",
    "lazio_autotutela_bollo",
)


def test_all_official_form_pairs_are_present():
    assert {path.stem for path in CORPUS.glob("*.txt")} == set(DOCUMENTS)
    assert {path.name.removesuffix(".gold.json") for path in CORPUS.glob("*.gold.json")} == set(DOCUMENTS)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_fiscal_codes_in_complete_official_forms(name):
    raw = (CORPUS / f"{name}.txt").read_text(encoding="utf-8")
    gold = json.loads((CORPUS / f"{name}.gold.json").read_text(encoding="utf-8"))
    original = normalize_quotes(sanitize(raw))

    assert len(raw) >= 1_000
    assert gold["source"].startswith("https://")
    assert len(gold["source_sha256"]) == 64
    # Filling fields may shorten runs of underscores, but must not silently
    # turn a full source into a short excerpt.
    assert len(raw) >= gold["source_extracted_characters"] * 0.95
    group_entities(gold)
    values = remove_values(gold)
    assert values
    assert all(present(value, original) for value in values + gold["must_keep"])

    fiscal_codes = [value for value in values if gold["shapes"].get(value) == "cf"]
    assert fiscal_codes
    output, report = anonymize(raw, Config(keep_roles=("giudice",), **gold["config"]))
    assert report.replacements > 0
    assert not [value for value in fiscal_codes if present(value, output)]
