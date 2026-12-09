"""Interpret saved review state without changing its public representation."""
from copy import deepcopy
from hashlib import sha256

from .constraints import ReviewState
from .detection import collect_candidates
from .model import person_key
from .policy import apply_person_policy, resolve


def prepare_review(text, config, review, seeds, evidence):
    """Return effective matching rules, submitted people and reusable detection.

    On the discovery revision, unchanged rows describe what was found, not new
    literal search rules. Reconstruct the original decisions to tell the two apart.
    On a different revision every saved row becomes a rule for the new text.
    """
    revision = sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()
    rules = list(review.by_id.values())
    native = None
    if not rules and not review.content["occurrences"]:
        review.content["discovery_revision"] = revision
    elif rules and review.content.get("discovery_revision") == revision:
        native = collect_candidates(text, config, deepcopy(seeds), evidence, {})
        _, candidates, _ = native
        candidates = apply_person_policy(candidates, {}, config)
        baseline = ReviewState(None)
        baseline.reserve_source_tags(text)
        for decision in resolve(candidates, len(text), config):
            baseline.assign(decision, config)
        rules = review.changed_rules(baseline)

    submitted = {person_key(row["name"]): row for row in rules if "name" in row}
    return rules, submitted, native
