# Reusable public-authority forms

Six complete source-derived text fixtures: AIFA's two requests for access to
documents, two adverse-reaction reporting forms, a declaration for marketing
authorizations, and AgID's 2019 incident-notification spreadsheet. Their gold
files record source URLs, SHA-256 hashes, and the synthetic identities and
contact details inserted into the text. Annotations cover the inserted values;
they do not exhaustively annotate every possible false positive or identifier.

AIFA forms were extracted with the frontend's PDF/DOCX readers. The AgID XLS
was converted to XLSX locally and all nonempty cells of its worksheet were
linearized in row order, including guidance and examples. This preserves textual
contents, not the original visual layout, formulas, or formatting. These fixtures
are modified for testing and should not be used as completed filing forms.

Source attribution: Agenzia Italiana del Farmaco and Agenzia per l'Italia
Digitale (AgID), as identified by the source URL in each gold file. AIFA's
[legal notice](https://www.aifa.gov.it/en/copyright) and AgID's
[legal notice](https://www.agid.gov.it/it/note-legali.html) state a default
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license for their data,
subject to any specific exceptions. The fixtures have been converted to text
and modified with invented details. Agency names and institutional contact
details remain for context; neither agency endorses the adaptations.

```bash
python -m pytest -q tests/test_modulistica_ccby.py
python evaluation/score_documents.py modulistica_ccby --no-ner
```
