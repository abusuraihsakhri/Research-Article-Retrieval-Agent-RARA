import re
from urllib.parse import urlparse, unquote

DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.I)

def normalize_doi(value: str) -> str:
    if not value:
        raise ValueError("Empty DOI")

    s = value.strip()
    s = unquote(s)

    # Remove common wrappers.
    s = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", s, flags=re.I)
    s = re.sub(r"^doi:\s*", "", s, flags=re.I)
    s = s.strip().strip("<>[](){}.,;")

    m = DOI_RE.search(s)
    if not m:
        raise ValueError(f"Could not find a valid DOI in: {value!r}")

    doi = m.group(0).rstrip(".,;")
    return doi

def safe_doi_filename(doi: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", doi)
