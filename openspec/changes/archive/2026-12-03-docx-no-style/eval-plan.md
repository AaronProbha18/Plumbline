## Applicability

N/A - only DOCX files that crash today change (they now parse). Instead of a full eval run, every golden DOCX is parsed before and after the fix and its title, sections and locators are asserted identical; the output is recorded in `verification.md`.
