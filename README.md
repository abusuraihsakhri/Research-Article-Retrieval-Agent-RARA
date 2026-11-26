# Research Article Retrieval Agent (RARA)

RARA is a local-first research article retrieval agent. It accepts a DOI, TXT file, or CSV file; discovers article metadata and access routes; retrieves an available PDF through an approved direct or authenticated browser session; records the result; and continuously improves its retrieval strategy based on observed outcomes.

The official project and brand name is **Research Article Retrieval Agent (RARA)**.

## What RARA does

RARA connects the complete retrieval workflow:

```text
DOI input
  ↓
DOI normalization
  ↓
Crossref metadata
  ↓ fallback
OpenAlex metadata
  ↓
Unpaywall and full-text link discovery
  ↓
Publisher adapter selection
  ↓
Learned strategy ranking
  ↓
Open-access HTTP retrieval or authenticated browser retrieval
  ↓
PDF + metadata + retrieval record
  ↓
SQLite outcome logging
  ↓
Strategy learning for future retrievals
```

Supported inputs:

- One DOI pasted into the desktop application
- TXT file with one DOI per line
- CSV file with a `doi`, `DOI`, `url`, or `URL` column

## Features

- Modern desktop dashboard
- DOI normalization for DOI URLs, `doi:` prefixes, and plain DOI values
- Crossref metadata lookup
- OpenAlex fallback metadata lookup
- Optional Unpaywall open-access discovery
- Crossref full-text link handling
- Publisher adapters for Elsevier, Springer Nature, Wiley, Taylor & Francis, Oxford University Press, BMJ, and Sage
- Persistent Playwright browser profile
- Manual institutional authentication and MFA support
- Reuse of one browser session across a batch
- Direct PDF retrieval where legally and technically available
- Manual-intervention queue for unresolved articles
- SQLite retrieval history
- Visible strategy-learning dashboard
- Date-based DOI output folders
- Windows, macOS, and Linux launchers
- Local regression tests

## Learning system

RARA has an empirical strategy-learning system. It does not rewrite its own source code or train a machine-learning model. Instead, it learns from retrieval outcomes and uses those observations to rank methods more effectively over time.

### Where the learning code lives

The main implementation is in:

```text
app/learning.py
app/database.py
app/retrieval.py
```

`StrategyLearner` provides two core operations:

```python
rank(domain, methods)
record(domain, method, success)
```

The retrieval engine calls `record()` after every attempted method:

- `success=True` when a valid PDF is saved
- `success=False` when the method fails

The result is persisted in SQLite rather than kept only in memory.

### What is learned

For each domain and method, RARA stores:

- Success count
- Failure count
- Last successful attempt
- Last failed attempt

Example methods include:

```text
oa_direct
publisher_direct
elsevier_browser
springer_nature_browser
wiley_browser
taylor_francis_browser
oxford_university_press_browser
bmj_browser
sage_browser
generic_browser
```

### How methods are ranked

RARA uses a smoothed empirical success rate:

```text
rate = (successes + 1) / (successes + failures + 2)
```

This prevents a method with only one lucky result from dominating immediately and gives new methods a fair starting probability.

Untried methods receive a small exploration bonus. A configurable exploration rate also allows occasional lower-ranked methods to be tried so the system does not get permanently stuck using one strategy.

Configuration:

```env
EXPLORATION_RATE=0.10
```

### How learning improves retrieval over time

Suppose RARA tries two methods for a domain:

```text
oa_direct:          1 success, 4 failures
publisher_browser:  5 successes, 1 failure
```

Future attempts for that domain will generally rank `publisher_browser` first. If the publisher changes its behavior and that method begins failing, the failure count increases and the ranking adapts.

The desktop dashboard exposes this information through:

- Total retrievals
- Successful retrievals
- Failed retrievals
- Items needing manual review
- Number of learned strategies
- Domain and method rows
- Success and failure counts
- Observed success rate
- Selected strategy for each retrieval

The learning database is stored locally at:

```text
data/agent.db
```

That file is intentionally excluded from GitHub because it contains local history.

## Access and security boundary

RARA is designed for legitimate access only. It does not:

- Bypass paywalls
- Defeat CAPTCHAs
- Bypass authentication
- Circumvent DRM
- Harvest passwords
- Store passwords or MFA secrets
- Evade institutional access controls

You authenticate manually in the browser using access you are authorized to use. The persistent browser profile may contain session cookies, so protect it like a sensitive local credential store:

```text
data/browser_profile/
```

Never share or commit this directory.

Session expiry, MFA prompts, device trust, and institutional policy remain controlled by the organization’s identity provider. RARA cannot and should not permanently bypass those controls.

## Installation

### Windows

1. Double-click `install.bat`.
2. Wait for dependency installation to complete.
3. Double-click `run.bat`.

The Windows launcher uses a hidden VBScript wrapper so no persistent CMD window remains behind the GUI. It exits automatically when the GUI closes.

If bundled Chromium cannot be downloaded because of a corporate certificate or proxy, RARA can use an installed Microsoft Edge or Google Chrome executable. Configure it in `.env`:

```env
BROWSER_EXECUTABLE_PATH=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
```

### macOS

```bash
chmod +x install.sh run.sh run.command
./install.sh
./run.sh
```

After installation, `run.command` can be double-clicked in Finder.

### Linux

```bash
chmod +x install.sh run.sh
./install.sh
./run.sh
```

The GUI requires a working Tk installation. On Debian/Ubuntu systems, this may require:

```bash
sudo apt install python3-tk
```

## Configuration

Copy the template:

```text
.env.example → .env
```

Important settings:

```env
# Required for Unpaywall API lookups.
UNPAYWALL_EMAIL=

# Optional polite-pool contact for Crossref.
CROSSREF_MAILTO=

USER_AGENT=PaperRetrievalAgent/1.0
HTTP_TIMEOUT=30
RETRIEVAL_DELAY=2
BROWSER_TIMEOUT=60000
EXPLORATION_RATE=0.10

# Optional installed Edge or Chrome executable.
BROWSER_EXECUTABLE_PATH=
```

Never commit `.env`.

## Using the desktop application

1. Start RARA with the platform launcher.
2. Enter one complete DOI, or browse for a TXT/CSV file.
3. Optionally enable planning-only mode.
4. Click **Start retrieval**.
5. Monitor the activity panel and learning dashboard.
6. Complete legitimate browser authentication if the publisher requires it.

Use complete DOI values. For example:

```text
10.1038/s41592-024-02455-8
```

An incomplete DOI such as `10.1038/s41592-024-02455` cannot resolve metadata and will not produce a publisher route.

## Output structure

Each retrieval is organized by the date it runs and by a safe DOI folder name:

```text
Output/
└── 12 Aug 2026/
    └── 10.1038_s41592-024-02455-8/
        ├── 10.1038_s41592-024-02455-8.pdf
        ├── 10.1038_s41592-024-02455-8-metadata.json
        └── 10.1038_s41592-024-02455-8-retrieval.json
```

Generated outputs are excluded from version control.

## Project structure

```text
app/
├── adapters/       Publisher-specific retrieval plans
├── browser.py      Persistent authenticated browser session
├── cli.py          Command-line interface
├── config.py       Environment and path configuration
├── database.py     SQLite schema and persistence
├── doi.py          DOI normalization and safe filenames
├── gui.py          Desktop dashboard
├── http.py         HTTP client with system certificate support
├── learning.py     Strategy ranking and outcome learning
├── metadata.py     Crossref, OpenAlex, and Unpaywall resolution
├── models.py       Metadata and retrieval result models
├── queue.py        Manual-intervention queue
├── retrieval.py    Retrieval orchestration
├── service.py      Batch and single-DOI services
└── storage.py      Date/DOI output storage
tests/              Regression tests
docs/               Architecture, security, and roadmap notes
```

## Tests

Run the local regression suite:

```bash
python -m unittest discover -s tests -v
```

The tests cover DOI normalization, database strategy persistence, input loading, and duplicate filtering. Live publisher retrieval depends on network access, browser availability, institutional authorization, and publisher behavior, so it is not run automatically in the test suite.

## Limitations

- Publisher HTML and PDF links can change.
- Some content requires active institutional authentication.
- Browser sessions expire according to organizational policy.
- CAPTCHA and MFA require manual user action.
- Network proxies and certificate inspection may require IT configuration.
- Retrieval success cannot be guaranteed for every DOI.
- Learning is empirical per domain and method; it is not a general language model.

## License

This project is licensed under the [MIT License](LICENSE).

## Citation

Sakhri, A. S. (2026). *Research Article Retrieval Agent (RARA)* (version 674d22f7df06) [Computer software]. Zenodo. [10.5281/zenodo.24566300](https://doi.org/10.5281/zenodo.24566300).
