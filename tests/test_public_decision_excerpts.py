"""Real decision layouts, kept local and independent of the source archive.

These passages were selected from evaluation/public_decisions_sample.json. Existing
publisher placeholders, legal wording, line breaks and reference numbers are retained;
the Constitutional Court judges' names are replaced with invented names. The tests
check only the values explicitly stated, not complete anonymity of the source decision.

Strict xfails document known gaps and become failures when the engine starts meeting
an expectation, so the marker can be removed after a fix is reviewed.
"""
import pytest

from pseudonimizzatore_legale import anonymize
from pseudonimizzatore_legale.verification import verify


# BDGT, Sentenza_V22_1624_2021.txt, "Motivi della decisione".
ASSESSMENT_NOTICE = (
    "Nell'ingiunzione di pagamento è richiamato un avviso di accertamento\n"
    "(1078138140104036) ed è indicata una data di notifica (29/12/2014).\n"
    "A causa della mancata costituzione del Comune di Scalea manca, in effetti, prova della\n"
    "notifica dell'avviso di accertamento, pur richiamato nell'ingiunzione di pagamento."
)

# BDGT, Sentenza_V10_6282_2021.txt, "Svolgimento del processo". The same 16-digit
# number is identified as a cartella in the decision's list of impugned acts.
TAX_DEBT_LIST = (
    "debitoria\" allegato all'atto introduttivo rilasciatogli il 9.12.2020 - le seguenti cartelle esattoriali n. \n"
    "07120160010169604, \n07120160027703538, \n07120160054480561, \n"
    "0712016066671750, \n07120160080758927, \n07120160110103558, \n"
    "07120170009392528 eccependone la mancata notifica;"
)

# Same BDGT decision: two "partite" of an identified cartella, not payment cards.
TAX_DEBT_ITEMS = (
    "oggetto anche del presente processo; che le partite \n"
    "nn. 0000000782730012 - 0000001470300011 della cartella n. 07120100095805427000 erano state \n"
    "sgravate ex lege, ai sensi dell'art. 4, comma 1, del D.L. n. 119/2018"
)

# BDGT, Sentenza_Z18_4313_2021.txt, from the party block to the impugned act.
# The preceding party cue matters: the heading alone is not misclassified.
TAX_APPEAL_HEADER = (
    "proposto da\nRicorrente_1 - CF_Ricorrente_1\n Difeso da\n"
    " Difensore_1 - CF_Difensore_1\n ed elettivamente domiciliato presso Email_1\n"
    "contro\nAg. Entrate Direzione Provinciale Di Viterbo - Via Ferroni 5 (loc.pietrare) 01100 Viterbo VT\n"
    " elettivamente domiciliato presso Email_2\nAvente ad oggetto l'impugnazione di: \n"
    "- pronuncia sentenza n. 460/2019 emessa dalla Commissione Tributaria Provinciale VITERBO sez. 1 e\n"
    "pubblicata il 23/10/2019\nAtti impositivi:\nSentenza n. 4313/2021\n"
    "Depositato il 28/09/2021\n- AVVISO DI ACCERTAMENTO n. 250TJZM000756 IRPEF-ALTRO 2013\n"
)

# Constitutional Court, ECLI_IT_COST_2010_375.txt, opening bench list. Names are
# invented, preserving token counts, case, punctuation and the original layout.
CONSTITUTIONAL_BENCH = (
    "composta dai signori: Presidente: Ugo FARAVELLI; Giudici : Paolo MASCAGNI, "
    "Alfio SANVITALE, Alfonso QUERENGHI, Franco MARIANI, Luigi ALBIERI, "
    "Gaetano BERNARDINI, Sabino CALVANI, Giuseppe BARONCELLI, Paolo Maria CORDARELLI, "
    "Giuseppe MONTEMAGNO, Alessandro PARAVENTI, Paolo GUERRINI, Giorgio VALDERRAMA,\n\n"
    "ha pronunciato la seguente\n\nORDINANZA"
)
BENCH_NAMES = (
    "Ugo FARAVELLI", "Paolo MASCAGNI", "Alfio SANVITALE", "Alfonso QUERENGHI",
    "Franco MARIANI", "Luigi ALBIERI", "Gaetano BERNARDINI", "Sabino CALVANI",
    "Giuseppe BARONCELLI", "Paolo Maria CORDARELLI", "Giuseppe MONTEMAGNO",
    "Alessandro PARAVENTI", "Paolo GUERRINI", "Giorgio VALDERRAMA",
)

# Cassazione, ECLI_IT_CASS_2010_4415CIV.txt, the party's counsel list. The
# unmasked counsel's name is invented; the publisher's other tags are retained.
CASSATION_COUNSEL = (
    "sul ricorso proposto da:\nfondazione Cassa di Risparmio di Foligno, in persona del legale\n"
    "rappresentante pro tempore, elettivamente domiciliata in Roma, viale\n"
    "Nominativo_1 11, presso gli avv.ti prof.ri Gonnelli Livia e\n"
    "Nominativo_2, che la rappresentano e difendono, giusta\n"
    "procura speciale per notaio Nominativo_3 di Foligno del 27\n"
    "febbraio 2006, Rep. n. 27685;"
)


def test_assessment_notice_number_is_kept():
    output, _ = anonymize(ASSESSMENT_NOTICE, keep_roles=("giudice",))
    assert "1078138140104036" in output


def test_all_tax_debt_numbers_in_list_are_kept():
    output, _ = anonymize(TAX_DEBT_LIST, keep_roles=("giudice",))
    for number in ("07120160010169604", "0712016066671750", "07120170009392528"):
        assert number in output


def test_both_tax_debt_items_are_kept():
    output, _ = anonymize(TAX_DEBT_ITEMS, keep_roles=("giudice",))
    assert "0000000782730012" in output
    assert "0000001470300011" in output


def test_revenue_agency_address_in_opposing_party_block_is_kept():
    output, _ = anonymize(TAX_APPEAL_HEADER, keep_roles=("giudice",))
    assert "Via Ferroni 5" in output


def test_assessment_heading_in_party_block_is_kept():
    output, _ = anonymize(TAX_APPEAL_HEADER, keep_roles=("giudice",))
    assert "AVVISO DI ACCERTAMENTO" in output


@pytest.mark.xfail(strict=True, reason="a constitutional bench introduced by Giudici is not recognized in full")
def test_constitutional_bench_is_kept_when_judges_are_kept():
    output, _ = anonymize(CONSTITUTIONAL_BENCH, keep_roles=("giudice",))
    assert all(name in output for name in BENCH_NAMES)


def test_cassation_counsel_in_mixed_placeholder_list_is_redacted():
    output, report = anonymize(CASSATION_COUNSEL, keep_roles=("giudice",))
    assert "Gonnelli Livia" not in output
    assert report.state["people"][0]["placeholder"] == "Nominativo_4"
    assert "Nominativo_1 11" in output and "Nominativo_2" in output
    assert anonymize(CASSATION_COUNSEL, keep_roles=("giudice",), state=report.state)[0] == output


def test_verification_flags_remaining_counsel_name_for_review():
    result = verify(CASSATION_COUNSEL)
    assert any("Gonnelli Livia" in finding.text for finding in result.residuals)
    assert result.status == "needs_review"


def test_neighbouring_procedural_references_are_kept():
    output, _ = anonymize(TAX_APPEAL_HEADER, keep_roles=("giudice",))
    assert "460/2019" in output
    assert "250TJZM000756" in output


def test_bench_names_remain_redacted_under_default_person_policy():
    output, _ = anonymize(CONSTITUTIONAL_BENCH)
    assert all(name not in output for name in BENCH_NAMES)


def test_counsel_titles_redact_a_list_without_taking_judges_or_companies():
    output, _ = anonymize("difesa dagli avv.ti prof.ri Gonnelli Livia e Belloccio Anastasia.",
                          first_names=False)
    assert "Gonnelli Livia" not in output and "Belloccio Anastasia" not in output
    for text in ("Il consigliere avv.ti prof.ri Gonnelli Livia ha pronunciato la sentenza.",
                 "gli avv.ti prof.ri Studio Legale S.r.l. hanno sede a Roma."):
        assert anonymize(text, keep_roles=("giudice",), first_names=False)[0] == text


def test_payment_cards_near_references_and_in_lists_still_disappear():
    for text in ("Le carte 4539148803436467, 5500000000000004 sono utilizzate.",
                 "cartella n. 0712016066671750; carta 4539148803436467."):
        output, _ = anonymize(text)
        assert "4539148803436467" not in output
        if "5500000000000004" in text:
            assert "5500000000000004" not in output

    # A generic list marker alone is not evidence that later numbers are tax acts.
    output, _ = anonymize("Le carte nn. 4539148803436467, 5500000000000004 sono utilizzate.")
    assert "5500000000000004" not in output


def test_wrapped_personal_address_still_disappears():
    text = ("Il sig. Gonnelli Livia, domiciliato presso lo studio\n"
            "dell'avv. Belloccio Anastasia, Via Roma 12, presenta ricorso.")
    output, _ = anonymize(text, first_names=False)
    assert "Via Roma 12" not in output


def test_party_block_still_finds_names_before_the_assessment_heading():
    text = ("proposto da\nZAPPACOSTA MALASPINA\nAvente ad oggetto l'impugnazione di:\n"
            "AVVISO DI ACCERTAMENTO n. 250TJZM000756")
    output, _ = anonymize(text, first_names=False)
    assert "ZAPPACOSTA MALASPINA" not in output
    assert "AVVISO DI ACCERTAMENTO" in output


def test_existing_source_tags_are_reserved_without_changing_explicit_state():
    source = "nominativo_1 e Nominativo_2; il sig. Zappacosta ricorre."
    output, report = anonymize(source)
    assert output == "nominativo_1 e Nominativo_2; il sig. Nominativo_3 ricorre."
    assert anonymize(source, state=report.state)[0] == output

    state = {"people": [{"name": "Zappacosta", "placeholder": "Nominativo_1"}]}
    explicit, _ = anonymize(source, state=state)
    assert explicit.endswith("il sig. Nominativo_1 ricorre.")
