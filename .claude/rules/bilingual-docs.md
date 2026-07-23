---
paths: ["src/fr/**", "src/en/**", "GLOSSARY.md", "README*.md"]
---
# Bilingual documentation

- A page added or renamed in `src/fr/` gets its twin in `src/en/` in the same change (same file name).
- Terminology follows `GLOSSARY.md`; add a term there before using a new one in either language.
- Code cells call `set_lang("fr")` or `set_lang("en")` once at the top of the page; never hard-code
  a chart title or legend.
- Each chapter: a TL;DR callout, at least one diagram or figure, a "key takeaways" section and
  the sources it relies on.
