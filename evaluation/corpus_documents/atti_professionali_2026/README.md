# Professional documents and public-body forms

These 35 document fixtures correspond to the public sources identified in their
gold files: tax appeals and observations, civil and administrative pleadings,
contracts, company minutes, two expert reports and forms for litigation,
mediation, enforcement, inheritance, access to records, customs and tax collection.
The source hash and extracted character count are recorded for each document.

For blank forms and templates, an invented person's name was inserted at an
identified party field, and a matching invented codice fiscale was added where
there was an obvious personal field. Other fields and alternative sections remain
blank. The names and fiscal codes in the gold files are the inserted test values;
they do not exhaustively annotate the rest of each source. Layout reflects text
extraction order, not a filled-in PDF or Word file.

Four fixtures are independently written fictional documents inspired by the
original defence brief, company minutes and two expert reports. They replace
previous transcriptions that contained real personal information; they do not
reproduce the full original documents. Their gold files are marked
`fixture_mode: synthetic`. All people, addresses, contact details and events in
these four examples are fictitious.

The other source-derived fixtures have not yet been individually cleared for
redistribution. Source availability does not itself establish a right to
redistribute them. Do not treat the scores as exhaustive privacy or precision
measurements.

The original scanned Lamezia expert report has no embedded text. Its synthetic
replacement is not an OCR transcript. The source-derived documents were
extracted using the frontend's PDF and DOCX text readers. Some may contain
extraction artifacts; text extraction does not establish visual completeness.

Run the fixture checks and the separate measurements with:

```bash
python -m pytest -q tests/test_atti_professionali_2026.py
python evaluation/score_documents.py atti_professionali_2026 --no-ner
```
