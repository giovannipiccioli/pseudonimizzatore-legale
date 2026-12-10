"""Wrapped legal forms and cities following private addresses."""
import pytest

from pseudonimizzatore_legale import Config, analyze


def redacted(text, kind):
    return [d.text for d in analyze(text, Config(companies=True, verify=False)).decisions
            if d.kind == kind and d.action == "redact"]


@pytest.mark.parametrize("gap", [" ", "\n", " \n  "])
def test_company_suffix_on_same_or_next_line(gap):
    text = f"La società Alpina Corallo{gap}S.r.l. ricorre."
    assert f"Alpina Corallo{gap}S.r.l." in redacted(text, "ORGANIZATION")


def test_company_suffix_does_not_cross_blank_line_or_absorb_institution():
    assert not redacted("Alpina Corallo\n\nS.r.l. ricorre.", "ORGANIZATION")
    assert not redacted("Agenzia delle Entrate\nS.p.A.", "ORGANIZATION")


@pytest.mark.parametrize("address,city", [
    ("residente in Via delle Magnolie 12, 20100 Milano", "Milano"),
    ("residente in Via delle Magnolie 12, Milano", "Milano"),
    ("Sig. Mario Malaspina\nVia Lorenteggio 157\n20146 MILANO", "MILANO"),
    ("residente in Via Verdi 12, 20099 Sesto San Giovanni", "Sesto San Giovanni"),
])
def test_city_after_private_address_is_redacted(address, city):
    assert city in redacted(address, "PLACE")


def test_city_after_public_address_stays_visible():
    text = "Agenzia delle Entrate\nCorso Bolzano 30, 10121 Torino"
    assert not redacted(text, "PLACE")


def test_unrelated_city_does_not_follow_private_address():
    text = "residente in Via Verdi 12. Il Tribunale di Roma decide."
    assert not redacted(text, "PLACE")
