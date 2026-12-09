"""Paired form fields seed one person without consuming their labels."""

import json
from pathlib import Path

import pytest

from evaluation.metrics import present
from pseudonimizzatore_legale import anonymize


@pytest.mark.parametrize("text", [
    "Nome Ottavio ______ Cognome Bracchetti _____",
    "(COGNOME) Bracchetti ___ (NOME) Ottavio ___",
    "Nome: Ottavio\nCognome: Bracchetti",
    "NOME\nOTTAVIO\nCOGNOME\nBRACCHETTI",
])
@pytest.mark.parametrize("first_names", [True, False])
def test_paired_fields_share_identity_with_prose(text, first_names):
    raw = text + "\nIl sig. Ottavio Bracchetti presenta istanza."
    output, _ = anonymize(raw, first_names=first_names)
    assert "Ottavio" not in output and "Bracchetti" not in output
    assert "OTTAVIO" not in output and "BRACCHETTI" not in output
    assert output.count("Nominativo_1") == 3
    assert "Nome" in output or "NOME" in output
    assert "Cognome" in output or "COGNOME" in output


def test_common_name_and_compound_surname():
    text = "Nome: Luca\nCognome: De Luca"
    output, _ = anonymize(text, first_names=False)
    assert output == "Nome: Nominativo_1\nCognome: Nominativo_1"


def test_party_heading_does_not_turn_the_label_into_a_second_person():
    text = "PRIMA PARTE ISTANTE\n\nNome Fulvio ______ Cognome Scardamaglia ______"
    output, _ = anonymize(text)
    assert "Nome Nominativo_1" in output
    assert "Cognome Nominativo_1" in output
    assert "Nominativo_2" not in output


def test_people_with_the_same_given_name_remain_distinct():
    text = "Nome Mario Cognome Rossi\nNome Mario Cognome Bianchi"
    output, _ = anonymize(text, first_names=False)
    assert output == ("Nome Nominativo_1 Cognome Nominativo_1\n"
                      "Nome Nominativo_2 Cognome Nominativo_2")


@pytest.mark.parametrize("text", [
    "Nome: ___ Cognome: ___",
    "Nome: ___\nCognome: Rossi",
    "Nome: Luca\n\nCognome: Rossi",
    "Nome: Luca\nData: 10/05/2020\nCognome: Rossi",
    "Nome: Mario Cognome: Rossi S.r.l.",
    "Nome Mario Cognome Rossi123",
    "Nome Mario Cognome Non indicato",
])
def test_empty_distant_or_company_fields_do_not_seed_a_person(text):
    output, _ = anonymize(text, first_names=False, sanitize=False)
    assert output == text


@pytest.mark.parametrize("family,name", [
    ("modulistica_ccby", "aifa_accesso_formale"),
    ("modulistica_ccby", "aifa_accesso_generalizzato"),
    ("modulistica_ccby", "aifa_reazione_paziente"),
    ("atti_professionali_2026", "antiriciclaggio_persona_fisica"),
    ("atti_professionali_2026", "antiriciclaggio_persona_giuridica"),
    ("atti_professionali_2026", "mediazione_adesione"),
    ("atti_professionali_2026", "mediazione_congiunta"),
    ("atti_professionali_2026", "mediazione_domanda"),
    ("atti_professionali_2026", "roma_camera_domanda"),
    ("atti_professionali_2026", "roma_eredita_minore"),
    ("atti_professionali_2026", "sardegna_ulteriore_invitato"),
    ("atti_professionali_2026", "sardegna_ulteriore_istante"),
])
def test_paired_names_in_complete_forms(family, name):
    corpus = Path(__file__).resolve().parents[1] / "evaluation/corpus_documents" / family
    raw = (corpus / f"{name}.txt").read_text(encoding="utf-8")
    gold = json.loads((corpus / f"{name}.gold.json").read_text(encoding="utf-8"))
    names = [value for group in gold["must_remove_entities"] if group["kind"] == "name"
             for value in group["values"]]
    assert names
    output, _ = anonymize(raw, first_names=False)
    assert not [value for value in names if present(value, output)]
