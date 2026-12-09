"""The name-shape scan of the review step.

`verify` reports every run of two to four capitalised words left in the output, because
it cannot tell a name from a heading. These cases pin what it may drop and, as important,
what it must go on reporting: a phrase is dropped only when, as a whole, it cannot be a
person, never because of the words around it. Names are invented.
"""
import pytest

from pseudonimizzatore_legale import Config, anonymize
from pseudonimizzatore_legale.verification import verify


def reported(text: str) -> list[str]:
    return [item.text for item in verify(text).residuals
            if item.source == "verification:name-shape"]


@pytest.mark.parametrize("text", [
    # articles, titles, roles and the words of a heading
    "Il Presidente",
    "Il Segretario",
    "Sezione Terza",
    "Sezioni Riunite",
    "Data Udienza",
    "Consigliere Dott. ",
    "IN NOME DEL POPOLO ITALIANO",
    "CORTE DI GIUSTIZIA TRIBUTARIA DI PRIMO GRADO DI BOLOGNA",
    "SEZIONE GIURISDIZIONALE PER LA REGIONE",
    # a comune, with or without its province
    "Reggio Calabria",
    "Gualdo Tadino",
    "Alessandria AL",
    # a company, which stays by default, with its legal form after it
    "la società Orsetti Valdambra S.a.s. di",
    "contro Ginevra Boldrocchi S.r.l., in persona del",
])
def test_phrases_that_cannot_be_a_person_are_not_reported(text):
    assert reported(text) == []


@pytest.mark.parametrize("text, expected", [
    # a surname that is also a word of the layout: the particle makes it a surname
    ("Il ricorso di Del Giudice", ["Del Giudice"]),
    ("sentito Lo Giudice", ["Lo Giudice"]),
    ("Giudice Primo", ["Giudice Primo"]),
    ("Gentile Marta", ["Gentile Marta"]),
    # an article before a surname
    ("Il Malaspina insiste", ["Il Malaspina"]),
    # a comune that opens with a first name may be a person
    ("la sig.ra Alice Castello", ["Alice Castello"]),
    # a name next to a role or a heading is still a name
    ("Il Presidente Verdi firma", ["Il Presidente Verdi"]),
    ("Mario Verdi Presidente", ["Mario Verdi Presidente"]),
    ("Sezione Terza Luigi Verdi", ["Sezione Terza Luigi Verdi"]),
    # no legal form: nothing says it is a company
    ("la Nautica Brancaleone", ["Nautica Brancaleone"]),
])
def test_names_and_possible_names_are_still_reported(text, expected):
    assert reported(text) == expected


def test_a_two_part_tag_is_not_read_as_a_name():
    assert reported("Ecco La Numero_carta_1.") == []


def titled(text: str, protected=()) -> list[str]:
    return [item.text for item in verify(text, protected_spans=protected).residuals
            if item.source == "verification:title-name"]


@pytest.mark.parametrize("text, expected", [
    # a surname the replacing patterns refuse (a common word) or never read
    ("l'avv. Casa si dichiarava difensore", ["Casa"]),
    ("la sig.ra Esposito ha percepito", ["Esposito"]),
    ("il geometra Brambillasca firma", ["Brambillasca"]),
    ("il notaio Strano ha rogato", ["Strano"]),
    # the doctor is a person, whoever else carries the title
    ("il consulente dott. Verdi firma", ["Verdi"]),
    ("la prof.ssa Bianchi insegna", ["Bianchi"]),
    # a first name alone is a name too
    ("l'avv. Sergio e l'avv. Piero", ["Sergio", "Piero"]),
])
def test_a_word_after_a_title_is_reported(text, expected):
    assert titled(text) == expected


@pytest.mark.parametrize("text", [
    # a judicial role before the title, after the name, or alone on the line above or below
    "il Presidente dott. Verdi firma",
    "Giudice dr.ssa Bianchi",
    "dott. Verdi   Presidente",
    "dr. Verdi, Giudice",
    "Il Presidente\ndott. Verdi\nsegue",
    "dott.ssa Bianchi\nIl Giudice\nsegue",
    # an adjective of a role, a tag, our own initials
    "l'Avvocato Generale ha concluso",
    "il perito Unico",
    "il notaio Nominativo_1 ha rogato",
    "il dott. M.R. ha firmato",
])
def test_a_word_after_a_title_is_left_when_it_cannot_be_a_person_or_is_a_judge(text):
    assert titled(text) == []


def test_a_surname_of_a_kept_judge_is_left_after_the_titles_judges_carry():
    text = "Il Collegio: Anita Verdi. Come ha scritto il dott. Verdi nella sentenza"
    start = text.index("Anita")
    judge = [(start, start + len("Anita Verdi"))]
    assert titled(text, judge) == []
    # …but not after a trade, and not when nobody was kept
    assert titled(text.replace("dott.", "geom."), judge) == ["Verdi"]
    assert titled(text) == ["Verdi"]


def test_a_name_already_reported_as_a_name_keeps_that_report():
    assert reported("la sig.ra Alice Castello") == ["Alice Castello"]
    assert titled("la sig.ra Alice Castello") == []


# ── the headings of tax acts ──────────────────────────────────────────────────────────
# A client's file opens with one: an avviso, a cartella, a verbale, an istanza. Reported
# as a possible name, it would hold nearly every such file for review.

VAULT = dict(roles=True, companies=True, keep_roles=("giudice",))


@pytest.mark.parametrize("heading", [
    "AVVISO DI ACCERTAMENTO n. TMB0301234/2024",
    "AVVISO DI ACCERTAMENTO E DI IRROGAZIONE DELLE SANZIONI",
    "AVVISO DI ACCERTAMENTO ESECUTIVO",
    "AVVISO DI LIQUIDAZIONE DELL'IMPOSTA ED IRROGAZIONE DELLE SANZIONI",
    "AVVISO DI RETTIFICA E LIQUIDAZIONE",
    "AVVISO DI INTIMAZIONE",
    "AVVISO DI ADDEBITO",
    "AVVISO ISCRIZIONE IPOTECARIA",
    "CARTELLA DI PAGAMENTO n. 11720240012345678000",
    "INTIMAZIONE DI PAGAMENTO",
    "INGIUNZIONE FISCALE",
    "COMUNICAZIONE PREVENTIVA DI ISCRIZIONE IPOTECARIA",
    "ESTRATTO DI RUOLO",
    "RELATA DI NOTIFICA",
    "ATTO DI CONTESTAZIONE DELLE SANZIONI",
    "ATTO DI IRROGAZIONE DELLE SANZIONI",
    "PROCESSO VERBALE DI CONSTATAZIONE",
    "COMUNICAZIONE DI IRREGOLARITÀ",
    "INVITO AL CONTRADDITTORIO",
    "SCHEMA DI ATTO",
    "RICHIESTA DI DOCUMENTI",
    "ISTANZA DI ACCERTAMENTO CON ADESIONE",
    "ISTANZA DI AUTOTUTELA",
    "ISTANZA DI RIMBORSO",
    "DINIEGO DI RIMBORSO",
    "DEFINIZIONE AGEVOLATA",
    "RICORSO CON ISTANZA DI SOSPENSIONE",
    "RICORSO PER L'ANNULLAMENTO",
    "PROPOSTA DI MEDIAZIONE",
    "MEMORIA ILLUSTRATIVA",
    "PRIMA MEMORIA INTEGRATIVA",
    "CONTRODEDUZIONI DELL'UFFICIO",
    "ATTO DI APPELLO",
    "VERBALE DI UDIENZA E DI CONCILIAZIONE",
    "ECCEZIONE DI PRESCRIZIONE",
    "PERIODO D'IMPOSTA 2019",
    "IRPEF ADDIZIONALE REGIONALE ADDIZIONALE COMUNALE",
    "TASSE AUTOMOBILISTICHE",
    "RIEPILOGO DEGLI IMPORTI DOVUTI",
    "MODALITÀ DI PAGAMENTO",
    "RESPONSABILE DEL PROCEDIMENTO",
])
def test_the_heading_of_a_tax_act_passes_the_checks(heading):
    _, report = anonymize(heading + "\n", Config(**VAULT))
    assert report.replacements == 0
    assert report.status == "passed_checks", report.residuals


@pytest.mark.parametrize("text, expected", [
    # on the next line, after it, or after a field label the replacing patterns do not read
    ("AVVISO DI ACCERTAMENTO\nErmanno Bortolami", ["Ermanno Bortolami"]),
    ("CARTELLA DI PAGAMENTO intestata a Ermanno Bortolami", ["Ermanno Bortolami"]),
    ("Intestatario: BORTOLAMI ERMANNO", ["BORTOLAMI ERMANNO"]),
    # on the same line the heading and the surname are one phrase, still reported
    ("AVVISO DI ACCERTAMENTO Bortolami Ermanno", ["AVVISO DI ACCERTAMENTO Bortolami"]),
    # a particle still makes a surname of a word of the layout
    ("ATTO DI APPELLO\nDel Giudice Ottavio", ["Del Giudice Ottavio"]),
    # a surname that is the word of a tax act, next to a first name
    ("Ottavio Ricorso", ["Ottavio Ricorso"]),
    ("RICORSO OTTAVIO", ["RICORSO OTTAVIO"]),
])
def test_a_name_next_to_the_heading_of_a_tax_act_is_still_reported(text, expected):
    assert reported(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("difeso dall'avv. Cartella", ["Cartella"]),
    ("il sig. Verbale ha presentato ISTANZA DI RIMBORSO", ["Verbale"]),
    ("la signora Memoria", ["Memoria"]),
])
def test_a_surname_that_is_the_word_of_a_tax_act_is_reported_after_a_title(text, expected):
    assert titled(text) == expected


def test_a_person_named_like_a_tax_act_is_caught_when_a_cue_announces_them():
    # a party cue: replaced, and the heading on the same page does not hold the file
    output, report = anonymize(
        "Il ricorrente Ottavio Ricorso impugna la CARTELLA DI PAGAMENTO n. "
        "11720240012345678000.\n", Config(**VAULT))
    assert "Ricorso" not in output and report.replacements == 1
    assert report.status == "passed_checks"
    # a title the replacing patterns do not read: the file is held, for that surname alone
    output, report = anonymize(
        "AVVISO DI ACCERTAMENTO n. TMB0301234/2024\n"
        "Il contribuente Ermanno Bortolami, difeso dall'avv. Cartella.\n", Config(**VAULT))
    assert report.status == "needs_review"
    assert [item.text for item in report.residuals] == ["Cartella"]
