"""Bounded form labels and register entries through the public API."""

import pytest

from pseudonimizzatore_legale import anonymize
from pseudonimizzatore_legale.verification import verify


@pytest.mark.parametrize("text", [
    "Data di nascita: 12/05/1968",
    "DATA DI NASCITA RICHIEDENTE\n12/05/1968",
    "Nato/a a: Lugo il: 12/05/1968",
])
def test_birth_date_in_an_explicit_field(text):
    output, report = anonymize(text)
    assert "12/05/1968" not in output
    assert "Data_nascita_1" in output
    assert not any(finding.text == "12/05/1968" for finding in report.residuals)


def test_birthplace_with_colon_is_also_removed():
    output, _ = anonymize("Nato/a a: Lugo il: 12/05/1968")
    assert "Lugo" not in output


def test_birth_label_does_not_consume_a_later_procedure_date():
    text = "Data di nascita: non indicata. Data di notifica: 12/05/1968"
    assert "12/05/1968" in anonymize(text)[0]


def test_verification_flags_an_unremoved_birth_field():
    result = verify("Data di nascita: 12/05/1968")
    assert result.status == "needs_review"
    assert any(item.text == "12/05/1968" for item in result.residuals)


def test_labeled_notary_name_and_register_are_distinct():
    text = "Registro Imprese\nNotaio: DI BENEDETTO OSVALDO\nNumero repertorio: 4"
    output, _ = anonymize(text, first_names=False)
    assert "DI BENEDETTO OSVALDO" not in output
    assert "Registro Imprese" in output
    assert "Numero repertorio: 4" in output


def test_personal_address_field_and_public_office_address():
    text = ("Il Richiedente\n\nIndirizzo Via Toledo 120\n\n"
            "Agenzia delle Entrate indirizzo Via Roma 12")
    output, _ = anonymize(text)
    assert "Via Toledo 120" not in output
    assert "Via Roma 12" in output


def test_unqualified_address_field_is_not_automatically_private():
    text = "Indirizzo Via Roma 12"
    assert text in anonymize(text)[0]


def test_fiscal_code_alone_does_not_make_a_company_address_personal():
    text = "Società Alfa S.r.l.\nCodice fiscale 01234567890\n\nIndirizzo Via Roma 12"
    assert "Via Roma 12" in anonymize(text)[0]
