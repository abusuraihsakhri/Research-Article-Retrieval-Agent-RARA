# Scholarly Retrieval Agent

A local-first research article retrieval tool for DOI-based workflows.

It resolves DOI metadata, discovers open-access or publisher links, retrieves PDFs through approved direct or authenticated browser access, records outcomes in SQLite, and learns which retrieval strategies work best for each domain.

## Features

- Desktop GUI for a single DOI or TXT/CSV batches
- Crossref and OpenAlex metadata fallback
- Unpaywall open-access discovery
- Publisher adapters for common scholarly platforms
- Persistent browser profile for legitimate manual authentication
- Manual-intervention queue
- SQLite retrieval history and strategy learning
- Date-organized DOI output folders
- Windows, macOS, and Linux launchers

## Access and security

This project does not bypass paywalls, CAPTCHA, authentication, DRM, or access controls. You must authenticate manually using access you are authorized to use.

Passwords and MFA secrets are never stored by the application. The browser profile may contain active session cookies and must not be shared or committed.

## Windows setup

1. Run `install.bat` once.
2. Double-click `run.bat` to open the GUI.

The Windows launcher runs without leaving a CMD window open. It uses an existing Edge or Chrome installation when configured or detected.

## macOS setup

```bash
chmod +x install.sh run.sh run.command
./install.sh
./run.sh
```

You can also double-click `run.command` after installation.

## Linux setup

```bash
chmod +x install.sh run.sh
./install.sh
./run.sh
```

## Using the GUI

Enter one complete DOI, or select a `.txt`/`.csv` file. TXT files contain one DOI per line. CSV files must contain a `doi`, `DOI`, `url`, or `URL` column.

The dashboard shows retrieval totals and learned strategy statistics. Each result displays the selected method and any failure reason.

## Output

Results are saved locally under:

```text
Output/<date>/<doi>/
```

For example:

```text
Output/12 Aug 2026/10.1038_s41592-024-02455-8/
```

Each successful retrieval may contain the DOI-named PDF, metadata JSON, and retrieval JSON.

## Configuration

Copy `.env.example` to `.env` and set optional values such as `UNPAYWALL_EMAIL`, `CROSSREF_MAILTO`, and `BROWSER_EXECUTABLE_PATH`.

Never commit `.env`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Repository safety

The repository excludes local environments, browser profiles, databases, downloaded papers, generated outputs, logs, and `.env` files through `.gitignore`.
