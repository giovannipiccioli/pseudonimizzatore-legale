"""Collect document evidence and turn it into span candidates.

Person seeds and judicial evidence are gathered by the caller once. This module resolves
person identities and proposes matches; it does not apply output policy or rewrite text.
"""
from __future__ import annotations

import regex as re

from . import patterns as P, seeds as seeds_mod
from .candidates import make_candidate
from .model import Candidate
from .merging import classify_judges, supplied_role
from .people import _propose_given_names, _propose_initials, _propose_people
from .policy import (
    PRI_ADDRESS, PRI_COMPANY, PRI_PROTECTED, PRI_STRUCTURED,
)


def _first_group(match: re.Match) -> int:
    for index in range(1, (match.lastindex or 0) + 1):
        if match.group(index) is not None:
            return index
    return 0


def _propose_case_numbers(text: str, evidence, out: list[Candidate]) -> None:
    for start, end in evidence.spans:
        out.append(make_candidate(
            text, start, end,
            kind="CASE_NUMBER",
            source="legal_role:case_number",
            priority=PRI_PROTECTED,
            role="Numero",
            protection="case_number",
            reason="procedural identifier kept by policy",
        ))


_COMPANY_INTRO = re.compile(
    r"(?i:(?:(?:di|del|della|dei|degli|delle|il|lo|la|le|gli|e)\s+)+)"
)

#: A capitalised common noun opening a sentence ("Socio della Alfa S.r.l.") is prose,
#: not part of the company name; the name pattern takes any capitalised word.
_COMPANY_LEAD_NOUN = re.compile(
    r"(?P<noun>\p{L}+)\s+(?i:(?:di|del|della|dei|degli|delle)\s+)")


def _company_lead_length(value: str) -> int:
    """Length of a leading common noun plus its preposition, else 0."""
    lead = _COMPANY_LEAD_NOUN.match(value)
    if lead and lead.group("noun").casefold() in seeds_mod.common_words():
        return lead.end()
    return 0


def _propose_structured(text: str, out: list[Candidate]) -> None:
    for label, pattern, group in P.STRUCTURED:
        for match in pattern.finditer(text):
            index = _first_group(match) if group else 0
            value = match.group(index)
            if not value or not P.STRUCTURED_CHECKS.get(label, bool)(value.strip()):
                continue
            out.append(make_candidate(
                text,
                match.start(index),
                match.end(index),
                kind=label.upper(),
                source=f"regex:{label.casefold()}",
                priority=PRI_STRUCTURED,
                role=label,
                label=label,
                value=value.strip(),
                reason="structured identifier",
            ))


def _public_block(text: str, start: int) -> bool:
    """Whether the address line at `start` closes a block that names a public body or
    a company: "Spett.le⏎Agenzia delle Entrate⏎Direzione Provinciale di Torino⏎Corso
    Bolzano 30, 10121 Torino" is the Agency's address. The block runs back to the
    previous blank line."""
    head = re.split(r"\n[^\S\n]*\n", text[max(0, start - 300):start])[-1]
    return bool(P.INSTITUTION_HEAD.search(head) or P.COMPANY_SUFFIX_RE.search(head))


#: (pattern, source, reason) for each address rule; group 1 is the address.
_ADDRESS_RULES = (
    (P.INDIRIZZO_RESIDENZA, "regex:residential_address",
     "residence, domicile, studio or property cue"),
    (P.INDIRIZZO_STUDIO_DOPO, "regex:studio_address", "notarial studio address"),
    (P.INDIRIZZO_RIGA, "regex:address_line",
     "address line of a letterhead, signature or addressee block"),
    (P.INDIRIZZO_CAMPO, "regex:address_field", "personal address field"),
)


_ADDRESS_CITY_AFTER = re.compile(
    r"(?:[^\S\r\n]*[,–-][^\S\r\n]*(?:\d{5}[^\S\r\n]+)?"
    r"|[^\S\r\n]+\d{5}[^\S\r\n]+"
    r"|[^\S\r\n]*\r?\n[^\S\r\n]*\d{5}[^\S\r\n]+)"
    r"(\p{Lu}[\p{L}'’\-]*(?:[^\S\r\n]+[\p{L}'’\-]+){0,4})")
_ADDRESS_CITY_AFTER_CAP = re.compile(
    r"[^\S\r\n]+(\p{Lu}[\p{L}'’\-]*(?:[^\S\r\n]+[\p{L}'’\-]+){0,4})")


def _propose_address_city(text: str, end: int, address: str, out: list[Candidate]) -> None:
    """Propose an ISTAT city immediately following an accepted private address."""
    suffix = text[end:]
    match = _ADDRESS_CITY_AFTER.match(suffix)
    if not match and re.search(r"\d{5}$", address):
        match = _ADDRESS_CITY_AFTER_CAP.match(suffix)
    if not match:
        return
    city = match.group(1)
    words = list(re.finditer(r"\S+", city))
    length = next((word.end() for word in reversed(words)
                   if seeds_mod.place_key(city[:word.end()]) in seeds_mod.comuni()), None)
    if length is not None:
        start = end + match.start(1)
        out.append(make_candidate(
            text, start, start + length, kind="PLACE", source="regex:address_city",
            priority=PRI_ADDRESS, role="Luogo", label="Luogo", value=city[:length],
            reason="city following a private address",
        ))


def _propose_addresses(text: str, out: list[Candidate]) -> None:
    for pattern, source, reason in _ADDRESS_RULES:
        for match in pattern.finditer(text):
            start, end = match.span(1)
            # A public body elects domicile at the Avvocatura dello Stato's offices
            # ("…, domiciliata in Roma, via dei Portoghesi 12, presso l'Avvocatura
            # generale"), and a party may be domiciled by statute at the court's own
            # office ("presso la Segreteria del Tar Lazio in Roma, via Flaminia, 189"):
            # public addresses, like a registered office. Look a little either side,
            # without crossing the semicolon that closes a party's clause.
            before = text[max(0, match.start() - 80):match.start()].rsplit(";", 1)[-1]
            after = text[end:end + 60].split(";", 1)[0]
            if re.search(r"(?i:avvocatura|(?:segreteria|cancelleria)\s+d)",
                         before + match.group(0) + after):
                continue
            # A property cue after a public body is that body's seat: "il Tribunale,
            # sito in …".
            if pattern is P.INDIRIZZO_RESIDENZA and P.PROPERTY_CUE.match(match.group(0)):
                head = text[max(0, match.start() - 40):match.start()]
                if P.INSTITUTION_HEAD.search(head) or P.COMPANY_SUFFIX_RE.search(head):
                    continue
            if pattern is P.INDIRIZZO_RIGA and _public_block(text, start):
                continue
            if pattern is P.INDIRIZZO_CAMPO:
                # The same label is used for institutional addresses. Require a
                # nearby personal field or applicant heading and refuse public blocks.
                head = text[max(0, match.start() - 300):match.start()]
                if (_public_block(text, start) or not re.search(
                        r"(?i:\b(?:richiedente|contribuente|residente|domiciliat[oa]|"
                        r"sottoscritt[oa])\b)", head)):
                    continue
            out.append(make_candidate(
                text,
                start,
                end,
                kind="ADDRESS",
                source=source,
                priority=PRI_ADDRESS,
                role="Indirizzo",
                label="Indirizzo",
                value=re.sub(r"\s+", " ", match.group(1)).strip(),
                reason=reason,
            ))
            _propose_address_city(text, end, match.group(1), out)


def _propose_places(text: str, out: list[Candidate]) -> None:
    """Birthplace and residence towns, only in their biographic slot."""
    comuni = seeds_mod.comuni()
    for match in P.LUOGO_BIOGRAFICO.finditer(text):
        words = list(re.finditer(r"\S+", match.group(1)))
        length = next((word.end() for word in reversed(words)       # longest prefix
                       if seeds_mod.place_key(match.group(1)[:word.end()]) in comuni),
                      None)                                         # that is a comune
        # A foreign birthplace, followed by its country in brackets ("nato a Wenzhou
        # (Repubblica Popolare Cinese)"). Two capitals are an Italian province instead.
        country = match.group(2)
        if (length is None and country and match.group(0)[:3].casefold() == "nat"
                and re.fullmatch(r"\p{Lu}[\p{L}'’]+(?:\s+\p{L}[\p{L}'’]+){0,3}", country)
                and not re.fullmatch(r"\p{Lu}{2}", country)):
            length = len(match.group(1))
        if length is not None:
            out.append(make_candidate(
                text,
                match.start(1),
                match.start(1) + length,
                kind="PLACE",
                source="regex:place",
                priority=PRI_ADDRESS,
                role="Luogo",
                label="Luogo",
                value=match.group(1)[:length],
                reason="birthplace or residence town",
            ))


def _person_named_company_start(
    text: str,
    start: int,
    value: str,
) -> int | None:
    """Return the company start when its name has a strong personal-name signal."""
    suffix = next(
        (match for match in P.COMPANY_SUFFIX_RE.finditer(value)
         if match.end() == len(value)),
        None,
    )
    if suffix is None:
        return None
    name = value[:suffix.start()].strip()
    name = re.sub(r"(?i:^societ[àa]\s+)", "", name)
    if P.PERSON_NAMED_COMPANY_FAMILY.search(name):
        without_marker = P.PERSON_NAMED_COMPANY_FAMILY.sub("", name).strip()
        if re.search(P.NAME_TOKEN, without_marker):
            return start

    line_start = max(text.rfind("\n", 0, start) + 1, start - 100)
    context = text[line_start:start]
    for family in reversed(list(P.PERSON_NAMED_COMPANY_FAMILY.finditer(context))):
        bridge = context[family.end():]
        if not P.PERSON_NAMED_COMPANY_BRIDGE.fullmatch(bridge):
            continue
        if not re.search(P.NAME_TOKEN, f"{bridge} {name}"):
            continue
        company_start = line_start + family.start()
        prefix = P.PERSON_NAMED_COMPANY_PREFIX.search(context[:family.start()])
        if prefix:
            prefix_start = prefix.start()
            intro = _COMPANY_INTRO.match(prefix.group())
            if intro:
                prefix_start += intro.end()
            if prefix_start < family.start():
                company_start = line_start + prefix_start
        return company_start

    pair = P.PERSON_NAMED_COMPANY_PAIR.fullmatch(name)
    if pair and all(
        P.PERSON_NAMED_COMPANY_SURNAME_END.search(part)
        for part in pair.groups()
    ):
        return start
    return None


def _propose_companies(text: str, out: list[Candidate]) -> None:
    for match in P.SOCIETA.finditer(text):
        start = match.start(1)
        # Introductory articles/prepositions are prose, not part of the name.
        # Strip them before checking institutions as well: "della Equitalia ..."
        # must receive the same protection as "Equitalia ...".
        prefix = _COMPANY_INTRO.match(match.group(1))
        if prefix:
            start += prefix.end()
        value = re.sub(r"\s+", " ", text[start:match.end(1)]).strip()
        institution_name = re.sub(r"(?i:^societ[àa]\s+)", "", value)
        if P.INSTITUTION_HEAD.match(institution_name) or P.COMPANY_SUFFIX_RE.fullmatch(value):
            continue
        # After the institution guard, which needs the head words ("Agenzia delle …").
        start += _company_lead_length(text[start:match.end(1)])
        value = re.sub(r"\s+", " ", text[start:match.end(1)]).strip()
        person_named_start = _person_named_company_start(text, start, value)
        if person_named_start is not None:
            start = person_named_start
            value = re.sub(r"\s+", " ", text[start:match.end(1)]).strip()
        out.append(make_candidate(
            text,
            start,
            match.end(1),
            kind="ORGANIZATION",
            source=("regex:person_named_company" if person_named_start is not None
                    else "regex:private_company"),
            priority=PRI_COMPANY,
            role="Società",
            label="Società",
            value=value,
            reason=("private company with a strong personal-name signal"
                    if person_named_start is not None else "private company"),
        ))


def collect_candidates(text, cfg, seeds, evidence, submitted):
    """Collect native candidates, optionally seeding additional person identities."""
    people = seeds.all((person["name"], supplied_role(person)) for person in submitted.values())
    warnings = []
    judicial_names = evidence.names | {person["name"] for person in submitted.values()
                                      if person.get("role") == "giudice"}
    people = classify_judges(people, judicial_names, submitted, warnings)

    candidates: list[Candidate] = []
    _propose_case_numbers(text, evidence, candidates)
    _propose_people(text, people, cfg, candidates)
    if cfg.first_names:
        _propose_given_names(text, people, cfg, candidates)
    if cfg.initials:
        _propose_initials(text, cfg, candidates)
    _propose_structured(text, candidates)
    _propose_addresses(text, candidates)
    _propose_places(text, candidates)
    _propose_companies(text, candidates)
    return people, candidates, warnings


