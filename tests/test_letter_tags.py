"""Tags lettered instead of numbered (`Config(letter_tags=True)`). All names are invented."""
from pseudonimizzatore_legale import Config, anonymize, restore
from pseudonimizzatore_legale.constraints import _letters


def test_letters_count_like_spreadsheet_columns():
    assert [_letters(n) for n in (1, 2, 26, 27, 52, 53, 702, 703)] == [
        "A", "B", "Z", "AA", "AZ", "BA", "ZZ", "AAA"]


def test_people_and_data_get_lettered_tags():
    source = ("Il ricorrente Mario Rossi, C.F. RSSMRA80A01H501U, è rappresentato "
              "dall'avv. Laura Bianchi; interviene Ada Malaspina.")
    output, report = anonymize(source, letter_tags=True)
    assert output == ("Il ricorrente Nominativo_A, C.F. CF_A, è rappresentato "
                      "dall'avv. Nominativo_B; interviene Nominativo_C.")
    assert [row["placeholder"] for row in report.state["people"]] == [
        "Nominativo_A", "Nominativo_B", "Nominativo_C"]
    output, _ = anonymize(source, letter_tags=True, roles=True)
    assert output.startswith("Il ricorrente Ricorrente_A, C.F. CF_A, è rappresentato dall'avv. Difensore_A")


def test_digit_tags_already_in_the_text_stay_and_are_not_restored():
    source = ("Come deciso per Nominativo_1 nella sentenza citata, "
              "il ricorrente Mario Rossi chiede l'annullamento.")
    output, report = anonymize(source, Config(letter_tags=True))
    assert output == ("Come deciso per Nominativo_1 nella sentenza citata, "
                      "il ricorrente Nominativo_A chiede l'annullamento.")
    text, restoration = restore("Nominativo_A, come Nominativo_1, impugna.", report.state)
    assert text == "Mario Rossi, come Nominativo_1, impugna."
    assert restoration.unknown == ["Nominativo_1"]


def test_supplied_placeholders_and_a_carried_state_keep_their_tags():
    state = {"people": [{"name": "Marta Zappacosta", "placeholder": "Parte_7"}]}
    output, report = anonymize("Marta Zappacosta e Ada Malaspina firmano.", letter_tags=True, state=state)
    assert output == "Parte_7 e Nominativo_A firmano."
    carried = {"people": report.state["people"], "data": report.state["data"]}
    output, _ = anonymize("Firma: Ada Malaspina. Teste: il sig. Ferruccio Vimercati.",
                          letter_tags=True, state=carried)
    assert output == "Firma: Nominativo_A. Teste: il sig. Nominativo_B."


def test_digits_remain_the_default():
    assert anonymize("Il sig. Mario Rossi ricorre.")[0] == "Il sig. Nominativo_1 ricorre."


def test_lettered_tags_are_not_taken_for_names_by_the_checks():
    source = ("Contribuente: il ricorrente Ferruccio Malaspina, nato il 3.4.1961.\n"
              "Socio della Brambillasca Costruzioni S.r.l., P.IVA 01234567890. La ricorrente "
              "insiste: il sig. Malaspina chiede l'annullamento.")
    digits = anonymize(source, companies=True, roles=True)
    letters = anonymize(source, companies=True, roles=True, letter_tags=True)
    assert "P.IVA IVA_A" in letters[0] and "Data_nascita_A" in letters[0]
    assert letters[1].status == digits[1].status == "passed_checks", letters[1].residuals
