from pathlib import Path
import csv

from .config import UNPAYWALL_EMAIL
from .doi import normalize_doi
from .metadata import MetadataResolver
from .database import Database
from .retrieval import Retriever
from .browser import BrowserSession

class AgentService:
    def __init__(self, reuse_browser=True):
        self.db = Database()
        self.resolver = MetadataResolver()
        self.browser_session = BrowserSession() if reuse_browser else None
        self._owns_browser_session = reuse_browser
        self.retriever = Retriever(self.db, self.browser_session)

    async def close(self):
        if self.browser_session is not None and self._owns_browser_session:
            await self.browser_session.close()

    def load_input_file(self, path: Path) -> list[str]:
        if path.suffix.lower() == ".csv":
            values = []
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                field = next(
                    (x for x in ["doi", "DOI", "url", "URL"]
                     if x in (reader.fieldnames or [])),
                    None
                )
                if field is None:
                    raise ValueError(
                        "CSV must contain a doi/DOI/url/URL column"
                    )
                for row in reader:
                    value = (row.get(field) or "").strip()
                    if value:
                        values.append(value)
            return values

        return [
            line.strip()
            for line in path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    def normalize_unique(self, values):
        output, seen = [], set()
        for value in values:
            try:
                doi = normalize_doi(value)
            except ValueError:
                continue
            key = doi.lower()
            if key not in seen:
                seen.add(key)
                output.append(doi)
        return output

    async def retrieve_doi(self, raw_doi, dry_run=False):
        doi = normalize_doi(raw_doi)
        metadata = self.resolver.resolve(doi, UNPAYWALL_EMAIL)
        if not dry_run and self.browser_session is not None:
            has_route = bool(
                metadata.url
                or metadata.oa_landing_url
                or metadata.oa_pdf_url
                or metadata.fulltext_urls
            )
            if has_route and self.browser_session.context is None:
                await self.browser_session.start(headless=False)
        return await self.retriever.retrieve(
            metadata.to_dict(),
            dry_run=dry_run
        )

    async def retrieve_file(self, path: Path, dry_run=False):
        if not path.exists():
            raise FileNotFoundError(f"Input file not found: {path}")
        values = self.load_input_file(path)
        dois = self.normalize_unique(values)
        if not dois:
            raise ValueError("Input file contains no valid DOIs")
        results = []

        # One persistent browser session for the entire batch.
        if not dry_run and self.browser_session is not None:
            await self.browser_session.start(headless=False)

        try:
            for i, doi in enumerate(dois, 1):
                print(f"[{i}/{len(dois)}] {doi}")
                try:
                    result = await self.retrieve_doi(
                        doi, dry_run=dry_run
                    )
                    results.append(result)
                    print(
                        f"  -> {result.status} "
                        f"{result.method or ''}"
                    )
                    if result.error:
                        print(f"  !! {result.error}")
                except Exception as exc:
                    print(f"  !! {exc}")
        finally:
            await self.close()

        return results
