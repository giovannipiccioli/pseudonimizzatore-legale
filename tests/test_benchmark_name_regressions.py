"""Name propagation and boundary cases found during benchmark review."""
import pytest

from pseudonimizzatore_legale import Config, analyze, render


def result(text):
    analysis = analyze(text, Config(companies=True, keep_roles=(), ner=None, verify=False))
    people = [d for d in analysis.decisions if d.kind == "PERSON" and d.action == "redact"]
    return render(analysis)[0], people


def test_distinctive_surname_propagates_but_street_names_are_protected():
    text = "Il sig. Mario Bellori ricorre. Bellori conclude. Via Mario Rossi 5."
    output, people = result(text)
    assert [d.text for d in people] == ["Mario Bellori", "Bellori"]
    assert "Via Mario Rossi 5" in output


@pytest.mark.xfail(strict=True, reason="party heading is absorbed into an all-common name")
@pytest.mark.parametrize("value,should_remain", [("CONTRO", True), ("Vincenzo Cittadino", False)])
def test_heading_and_all_common_full_name(value, should_remain):
    text = ("CONTRO Vincenzo Cittadino C.F. P.IVA 77805931514, "
            "elettivamente domiciliata in Foggia alla Via delle Magnolie 1; "
            "i contratti con Vincenzo Cittadino sono validi.")
    output, _ = result(text)
    assert (value in output) is should_remain


@pytest.mark.xfail(strict=True, reason="extra trailing word prevents a judge's full-name match")
@pytest.mark.parametrize("value,should_remain", [("Quanto", True), ("Maria Antonietta Arman", False)])
def test_judicial_name_with_trailing_prose(value, should_remain):
    text = ("Il Giudice dott.ssa Maria Antonietta Arman Quanto, poi, al danno morale. "
            "Maria Antonietta Arman conclude.")
    output, _ = result(text)
    assert (value in output) is should_remain


@pytest.mark.xfail(strict=True, reason="adjacent counsel names can be merged")
def test_adjacent_counsel_have_distinct_placeholders():
    _, people = result("Difeso da Mario Bellori Anna Rinaldi Luca Ferranti.")
    assert [d.text for d in people] == ["Mario Bellori", "Anna Rinaldi", "Luca Ferranti"]
    assert len({d.replacement for d in people}) == 3


def test_punctuated_counsel_have_distinct_placeholders():
    _, people = result("Difeso da Mario Bellori, Anna Rinaldi e Luca Ferranti.")
    assert [d.text for d in people] == ["Mario Bellori", "Anna Rinaldi", "Luca Ferranti"]
    assert len({d.replacement for d in people}) == 3


@pytest.mark.parametrize("name", ["Maria Grazia Rossi", "Luca Olinto Giovanni Claudi"])
def test_multi_part_person_is_not_split(name):
    _, people = result(f"Il sig. {name} ricorre.")
    assert [d.text for d in people] == [name]
