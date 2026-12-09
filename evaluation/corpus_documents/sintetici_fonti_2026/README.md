# Synthetic documents inspired by public sources

Twenty-three fictional, standalone documents inspired by the types and topics
of the remaining downloaded public-authority forms and corporate reports. Each
gold file links to the source used to select the document type and records its
hash; the text is independently written, not a transcription, translation or
anonymized reproduction of that source. In particular these are concise
synthetic cases, not full-text versions of the original reports and forms.

All people, organizations, contact details, case references and facts in the
fixture texts are invented. Three identities recur to make comparisons across
document types easier; they are not independent samples of real-world names.
Gold files annotate their names, fiscal codes, email addresses and one
address, as well as a case reference to keep. They do not measure other losses.
They should be used to exercise complete document processing, not to infer
performance on the source publications or their original formatting.

```bash
python -m pytest -q tests/test_sintetici_fonti_2026.py
python evaluation/score_documents.py sintetici_fonti_2026 --no-ner
```
