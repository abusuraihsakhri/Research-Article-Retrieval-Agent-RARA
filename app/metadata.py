from typing import Optional
from .http import client
from .config import CROSSREF_MAILTO
from .models import ArticleMetadata

class MetadataResolver:
    def crossref(self, doi: str) -> Optional[ArticleMetadata]:
        params = {}
        if CROSSREF_MAILTO:
            params["mailto"] = CROSSREF_MAILTO

        url = f"https://api.crossref.org/works/{doi}"
        try:
            with client() as c:
                r = c.get(url, params=params)
                if r.status_code != 200:
                    return None
                item = r.json().get("message", {})
        except Exception:
            return None

        authors = []
        for a in item.get("author", []):
            name = " ".join(x for x in [a.get("given"), a.get("family")] if x)
            if name:
                authors.append(name)

        year = None
        date_parts = (
            item.get("published-print", {}).get("date-parts")
            or item.get("published-online", {}).get("date-parts")
            or item.get("issued", {}).get("date-parts")
        )
        if date_parts and date_parts[0]:
            year = date_parts[0][0]

        links = []
        for link in item.get("link", []) or []:
            url = link.get("URL")
            if url:
                links.append(url)

        return ArticleMetadata(
            doi=doi,
            title=(item.get("title") or [None])[0],
            authors=authors,
            journal=(item.get("container-title") or [None])[0],
            publisher=item.get("publisher"),
            year=year,
            issn=item.get("ISSN"),
            url=item.get("URL"),
            fulltext_urls=links,
            source="crossref",
        )

    def openalex(self, doi: str) -> Optional[ArticleMetadata]:
        encoded = doi.replace("/", "%2F")
        url = f"https://api.openalex.org/works/https://doi.org/{encoded}"
        try:
            with client() as c:
                r = c.get(url)
                if r.status_code != 200:
                    return None
                item = r.json()
        except Exception:
            return None

        authors = []
        for a in item.get("authorships", []):
            author = a.get("author", {})
            if author.get("display_name"):
                authors.append(author["display_name"])

        source = item.get("primary_location", {}).get("source") or {}
        host_venue = item.get("host_venue") or {}
        journal = source.get("display_name") or host_venue.get("display_name")

        year = item.get("publication_year")
        return ArticleMetadata(
            doi=doi,
            title=item.get("title"),
            authors=authors,
            journal=journal,
            publisher=(source.get("host_organization_name") if source else None),
            year=year,
            issn=[],
            url=item.get("doi") or item.get("id"),
            source="openalex",
        )

    def unpaywall(self, doi: str, email: str) -> dict:
        if not email:
            return {}
        url = f"https://api.unpaywall.org/v2/{doi}"
        try:
            with client() as c:
                r = c.get(url, params={"email": email})
                if r.status_code != 200:
                    return {}
                return r.json()
        except Exception:
            return {}

    def resolve(self, doi: str, unpaywall_email: str = "") -> ArticleMetadata:
        metadata = self.crossref(doi) or self.openalex(doi)
        if metadata is None:
            metadata = ArticleMetadata(doi=doi)

        oa = self.unpaywall(doi, unpaywall_email)
        if oa:
            best = oa.get("best_oa_location") or {}
            metadata.oa_pdf_url = best.get("url_for_pdf")
            metadata.oa_landing_url = best.get("url")
            if not metadata.url:
                metadata.url = oa.get("doi_url")

        return metadata
