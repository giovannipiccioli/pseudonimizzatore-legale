"""Construct a detector proposal in normalized-input coordinates."""
from .model import Candidate, Mention


def make_candidate(
    text: str,
    start: int,
    end: int,
    *,
    kind: str,
    source: str,
    priority: int,
    role: str = "Nominativo",
    score: float = 1.0,
    full_name: bool = True,
    label: str | None = None,
    value: str | None = None,
    protection: str | None = None,
    reason: str = "",
) -> Candidate:
    return Candidate(
        mention=Mention(
            text=text[start:end],
            start=start,
            end=end,
            role=role,
            score=score,
            kind=kind,
            source=source,
            full_name=full_name,
        ),
        priority=priority,
        label=label,
        value=value,
        protection=protection,
        reason=reason,
    )


