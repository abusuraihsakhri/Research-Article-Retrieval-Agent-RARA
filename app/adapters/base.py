from dataclasses import dataclass, field
from typing import Iterable

@dataclass
class AdapterPlan:
    publisher: str
    domain: str
    methods: list[str] = field(default_factory=list)
    selectors: list[str] = field(default_factory=list)
    pdf_url_patterns: list[str] = field(default_factory=list)
    wait_after_load_ms: int = 2500
    notes: str = ""

class PublisherAdapter:
    name = "generic"
    domains: tuple[str, ...] = ()
    publisher_names: tuple[str, ...] = ()

    def matches(self, url: str = "", publisher: str = "") -> bool:
        u = (url or "").lower()
        p = (publisher or "").lower()
        return any(d in u for d in self.domains) or any(n in p for n in self.publisher_names)

    def plan(self, url: str, publisher: str = "") -> AdapterPlan:
        from urllib.parse import urlparse
        return AdapterPlan(
            publisher=publisher or self.name,
            domain=urlparse(url).netloc.lower(),
            methods=["publisher_browser"],
            selectors=self.selectors(),
            pdf_url_patterns=self.pdf_url_patterns(),
            notes=self.name,
        )

    def selectors(self) -> list[str]:
        return [
            "a[download]",
            "a[href$='.pdf']",
            "a[href*='/pdf']",
            "button:has-text('Download PDF')",
            "a:has-text('Download PDF')",
            "button:has-text('PDF')",
            "a:has-text('PDF')",
        ]

    def pdf_url_patterns(self) -> list[str]:
        return []

class ElsevierAdapter(PublisherAdapter):
    name = "elsevier"
    domains = ("sciencedirect.com", "elsevier.com")
    publisher_names = ("elsevier",)
    def selectors(self):
        return [
            "a[href*='/science/article/pii/']",
            "a[href*='/pdf/']",
            "a:has-text('Download PDF')",
            "button:has-text('Download PDF')",
            "a[aria-label*='PDF']",
        ]
    def pdf_url_patterns(self):
        return ["/science/article/pii/", "/pdf/"]

class SpringerNatureAdapter(PublisherAdapter):
    name = "springer_nature"
    domains = ("link.springer.com", "springernature.com", "nature.com")
    publisher_names = ("springer nature", "springer", "nature portfolio", "nature")
    def selectors(self):
        return [
            "a[data-track-action='download pdf']",
            "a[href*='/content/pdf/']",
            "a[href*='.pdf']",
            "a:has-text('Download PDF')",
            "button:has-text('Download PDF')",
        ]
    def pdf_url_patterns(self):
        return ["/content/pdf/", ".pdf"]

class WileyAdapter(PublisherAdapter):
    name = "wiley"
    domains = ("onlinelibrary.wiley.com", "wiley.com")
    publisher_names = ("wiley", "john wiley", "wiley-vch")
    def selectors(self):
        return [
            "a[href*='/doi/pdf/']",
            "a[href*='/doi/epdf/']",
            "a:has-text('PDF')",
            "button:has-text('PDF')",
            "a:has-text('Download PDF')",
        ]
    def pdf_url_patterns(self):
        return ["/doi/pdf/", "/doi/epdf/"]

class TaylorFrancisAdapter(PublisherAdapter):
    name = "taylor_francis"
    domains = ("tandfonline.com", "taylorandfrancis.com")
    publisher_names = ("taylor & francis", "taylor and francis")
    def selectors(self):
        return [
            "a[href*='/doi/pdf/']",
            "a[href*='/doi/epdf/']",
            "a:has-text('Download PDF')",
            "button:has-text('Download PDF')",
        ]
    def pdf_url_patterns(self):
        return ["/doi/pdf/", "/doi/epdf/"]

class OxfordAdapter(PublisherAdapter):
    name = "oxford_university_press"
    domains = ("academic.oup.com", "oup.com")
    publisher_names = ("oxford university press", "oup")
    def selectors(self):
        return [
            "a[href*='/article-pdf/']",
            "a[href*='/article/'][href*='pdf']",
            "a:has-text('PDF')",
            "button:has-text('PDF')",
        ]
    def pdf_url_patterns(self):
        return ["/article-pdf/", "pdf"]

class BMJAdapter(PublisherAdapter):
    name = "bmj"
    domains = ("bmj.com", "casereports.bmj.com", "jnnp.bmj.com")
    publisher_names = ("bmj", "bmj publishing group")
    def selectors(self):
        return [
            "a[href*='/content/']",
            "a[href*='.full.pdf']",
            "a:has-text('PDF')",
            "button:has-text('PDF')",
        ]
    def pdf_url_patterns(self):
        return [".full.pdf", "/content/"]

class SageAdapter(PublisherAdapter):
    name = "sage"
    domains = ("journals.sagepub.com", "sagepub.com")
    publisher_names = ("sage publishing", "sage publications", "sage")
    def selectors(self):
        return [
            "a[href*='/doi/pdf/']",
            "a[href*='/doi/epdf/']",
            "a:has-text('PDF')",
            "button:has-text('PDF')",
        ]
    def pdf_url_patterns(self):
        return ["/doi/pdf/", "/doi/epdf/"]
