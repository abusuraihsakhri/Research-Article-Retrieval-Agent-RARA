# Architecture

## Components

### DOI normalizer
Converts DOI URLs, `doi:` strings, and raw DOI values into canonical DOI strings.

### Metadata resolver
Uses Crossref first and OpenAlex as fallback. Unpaywall is used only when an email is configured.

### Access discovery
Finds OA PDF locations and publisher landing pages.

### Retrieval planner
Selects among supported retrieval methods based on historical performance.

### Browser
Playwright persistent Chromium profile. Authentication is performed manually.

### Learning
SQLite stores per-domain/per-method successes and failures.

### Storage
Each DOI receives a directory containing:
- article.pdf
- metadata.json
- retrieval.json

### Future verification
A future module can inspect:
- PDF magic bytes
- DOI
- title
- authors
- journal
- year

It is intentionally absent from V1.


## Publisher adapter layer

The adapter registry maps known publisher domains/names to a small deterministic workflow. Each adapter supplies:
- domain/publisher matching
- PDF/download selectors
- known PDF URL patterns
- a stable strategy name for learning

Current adapters:
- Elsevier / ScienceDirect
- Springer Nature / Springer / Nature
- Wiley
- Taylor & Francis
- Oxford University Press
- BMJ
- SAGE

Adapters do not bypass access controls. They operate inside the authenticated browser session and only follow normal page controls/URLs exposed by the publisher.

## Why this design

Publisher sites change. Keeping selectors and URL patterns in isolated adapters makes maintenance localized. The learning layer can then measure `elsevier_browser`, `wiley_browser`, etc. independently instead of treating all publisher browsing as one generic strategy.
