# Corpus for the fix

Put dated official scheme text here, one Markdown file per scheme page, for example `jsy_nhm.md`.

Each file starts with a short header.

```
---
scheme: JSY
source: https://nhm.gov.in/...   (the official page you read)
retrieved: 2026-12-20
---
```

Then paste the relevant text from the official page, in English or the page's own language, with a blank line between paragraphs. Each paragraph becomes one passage the fix can retrieve.

Rules for this folder

- Only official pages (ministry, state portal, myScheme, scheme FAQ). News can explain a change but is marked as news in the source line.
- Never copy text from the question bank's must_include or must_not fields. That would leak the answer key into the fix.
- Cover the schemes behind the 13 held-out seeds first, then the rest.
