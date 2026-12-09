"""Link accepted name observations into document-local identities.

Detection decides which observations are plausible. This module groups equivalent
names, folds unambiguous partial names, and attaches judicial evidence. It does not
search the document for aliases or decide what to redact.
"""
from __future__ import annotations

from .model import Entity, NameObservation, person_key

# When exactly the same identity is observed in several roles, a party beats counsel.
_ROLE_RANK = {"Ricorrente": 0, "Resistente": 1, "Difensore": 2, "Nominativo": 3}


class PersonMerger:
    """Accumulate accepted observations before linking partial names."""

    def __init__(self):
        self._by_key: dict[tuple[str, ...], Entity] = {}

    def add(self, name: str, role: str | None, source: str, *,
            trusted: bool = False) -> Entity:
        """Group the same full spelling in any order, retaining each observation."""
        entity = Entity(display=name, role=role or "Nominativo")
        observation = NameObservation(name, role, source)
        existing = self._by_key.get(entity.key)
        if existing is None:
            entity.variants.add(name)
            entity.sources.add(source)
            entity.observations.add(observation)
            self._by_key[entity.key] = entity
            return entity
        existing.variants.add(name)
        existing.sources.add(source)
        existing.observations.add(observation)
        if role is not None and (trusted or _ROLE_RANK.get(role, 9) < _ROLE_RANK.get(existing.role, 9)):
            existing.role = role
        if trusted or len(name) > len(existing.display):
            existing.display = name
        return existing

    def resolve(self) -> list[Entity]:
        """Fold a partial name into its unique nearest full-name host.

        Shortest first allows a chain of partial names to collapse. If two equally
        short hosts exist, leave the partial identity separate rather than guessing.
        Keep all observations for inspection, but do not promote a partial name's
        role or sources to the full identity: those fields drive policy, and the
        partial evidence may belong to a different person with the same name.
        """
        for key in sorted(self._by_key, key=len):
            seed = self._by_key.get(key)
            if seed is None:
                continue
            tokens = set(key)
            hosts = [s for k, s in self._by_key.items() if tokens < set(k)]
            if not hosts:
                continue
            shortest = min(len(s.key) for s in hosts)
            finalists = [s for s in hosts if len(s.key) == shortest]
            if len(finalists) == 1:
                finalists[0].variants |= seed.variants
                finalists[0].observations |= seed.observations
                del self._by_key[key]
        return list(self._by_key.values())


def supplied_role(person: dict) -> str | None:
    role = person.get("role")
    if role is None:
        return None
    return {"persona": "Nominativo", "avvocato": "Difensore"}.get(role, role.title())


# Broad party blocks can include a bench list. Require a stronger private-role cue
# before letting a detected private identity override the judicial evidence.
_PRIVATE_ROLE_SOURCES = {
    "regex:cf_adiacente",
    "regex:counsel",
    "regex:difeso_da",
    "regex:biografico",
    "regex:party_role",
    "regex:qualifica",
    "regex:proposto_da",
    "regex:nei_confronti",
    "regex:party_list",
    "regex:counsel_list",
    "regex:counsel_surname",
}

def classify_judges(people: list[Entity], judicial_names: set[str],
                     submitted: dict[tuple, dict], warnings: list[str]) -> list[Entity]:
    """Add judicial evidence to the same identity list used by all person matchers."""
    by_key = {person.key: person for person in people}
    for name in sorted(judicial_names):
        key = person_key(name)
        explicit = submitted.get(key)
        entity = by_key.get(key)
        if entity is not None:
            entity.observations.add(NameObservation(name, "Giudice", "legal_role:judge"))
        if explicit and explicit.get("role") not in (None, "giudice"):
            continue
        if entity and entity.sources & _PRIVATE_ROLE_SOURCES:
            warning = f"conflicting judicial/private-role evidence for {entity.display!r}"
            if warning not in warnings:
                warnings.append(warning)
            if not explicit or explicit.get("role") != "giudice":
                continue
            # A keep action or policy must not win over strong private evidence.
            entity.sources.add("conflict:judicial_role")
        if entity is None:
            entity = by_key[key] = Entity(name, "Giudice")
        entity.role = "Giudice"
        entity.variants.add(name)
        entity.sources.add("legal_role:judge")
        entity.observations.add(NameObservation(name, "Giudice", "legal_role:judge"))
    return list(by_key.values())


