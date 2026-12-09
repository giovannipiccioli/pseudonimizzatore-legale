"""Identity linking retains evidence without guessing ambiguous surnames."""
from pseudonimizzatore_legale.merging import PersonMerger, classify_judges
from pseudonimizzatore_legale.model import NameObservation


def test_merge_equivalent_and_partial_names_retains_observations():
    merger = PersonMerger()
    merger.add("Balestri", "Difensore", "regex:counsel_surname")
    merger.add("Luca Balestri", "Ricorrente", "regex:party_role")
    merger.add("BALESTRI LUCA", None, "lexicon:first_name")

    person, = merger.resolve()
    assert person.variants == {"Balestri", "Luca Balestri", "BALESTRI LUCA"}
    assert person.observations == {
        NameObservation("Balestri", "Difensore", "regex:counsel_surname"),
        NameObservation("Luca Balestri", "Ricorrente", "regex:party_role"),
        NameObservation("BALESTRI LUCA", None, "lexicon:first_name"),
    }
    # A partial mention's role/source is evidence, not proof about the full name.
    assert person.role == "Ricorrente"
    assert person.sources == {"regex:party_role", "lexicon:first_name"}


def test_shared_partial_name_is_not_assigned_to_either_person():
    merger = PersonMerger()
    merger.add("Balestri", "Nominativo", "regex:titolo_solo")
    merger.add("Luca Balestri", "Ricorrente", "regex:party_role")
    merger.add("Anna Balestri", "Resistente", "regex:party_list")

    people = {person.display: person for person in merger.resolve()}
    assert set(people) == {"Balestri", "Luca Balestri", "Anna Balestri"}
    assert people["Balestri"].observations == {
        NameObservation("Balestri", "Nominativo", "regex:titolo_solo")}
    assert all("Balestri" not in people[name].variants for name in ("Luca Balestri", "Anna Balestri"))


def test_nested_partial_names_preserve_all_evidence():
    merger = PersonMerger()
    merger.add("Luca", "Nominativo", "regex:saluto")
    merger.add("De Luca", "Nominativo", "regex:titolo_solo")
    merger.add("Antonio De Luca", "Ricorrente", "regex:party_role")
    person, = merger.resolve()
    assert {observation.name for observation in person.observations} == {
        "Luca", "De Luca", "Antonio De Luca"}


def test_conflicting_judicial_evidence_is_retained_without_changing_private_policy():
    merger = PersonMerger()
    merger.add("Luca Balestri", "Ricorrente", "regex:party_role")
    warnings = []
    person, = classify_judges(merger.resolve(), {"Luca Balestri"}, {}, warnings)
    assert person.role == "Ricorrente"
    assert NameObservation("Luca Balestri", "Giudice", "legal_role:judge") in person.observations
    assert "legal_role:judge" not in person.sources
    assert warnings
