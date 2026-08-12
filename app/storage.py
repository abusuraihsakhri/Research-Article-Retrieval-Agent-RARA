import json
from datetime import datetime
from pathlib import Path
from .config import OUTPUT_DIR
from .doi import safe_doi_filename


def retrieval_date_folder() -> str:
    return datetime.now().strftime("%d %b %Y")

def article_dir(doi: str) -> Path:
    # Keep each retrieval date separate and use the DOI as the article folder.
    date_folder = retrieval_date_folder()
    p = OUTPUT_DIR / date_folder / safe_doi_filename(doi)
    p.mkdir(parents=True, exist_ok=True)
    return p

def save_pdf(doi: str, content: bytes) -> Path:
    path = article_dir(doi) / f"{safe_doi_filename(doi)}.pdf"
    path.write_bytes(content)
    return path

def save_metadata(doi: str, metadata: dict):
    path = article_dir(doi) / f"{safe_doi_filename(doi)}-metadata.json"
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

def save_retrieval(doi: str, result: dict):
    path = article_dir(doi) / f"{safe_doi_filename(doi)}-retrieval.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
