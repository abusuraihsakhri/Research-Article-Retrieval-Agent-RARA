from dataclasses import dataclass, asdict
from typing import Optional, Any
import json

@dataclass
class ArticleMetadata:
    doi: str
    title: Optional[str] = None
    authors: Optional[list[str]] = None
    journal: Optional[str] = None
    publisher: Optional[str] = None
    year: Optional[int] = None
    issn: Optional[list[str]] = None
    pmid: Optional[str] = None
    url: Optional[str] = None
    oa_pdf_url: Optional[str] = None
    oa_landing_url: Optional[str] = None
    fulltext_urls: Optional[list[str]] = None
    source: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

@dataclass
class RetrievalResult:
    doi: str
    status: str
    method: Optional[str] = None
    source_url: Optional[str] = None
    file_path: Optional[str] = None
    error: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

def pretty_json(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False)
