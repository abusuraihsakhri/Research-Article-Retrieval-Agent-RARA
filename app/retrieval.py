import time
from pathlib import Path
from urllib.parse import urlparse, urljoin
import httpx

from .config import USER_AGENT, HTTP_TIMEOUT, RETRIEVAL_DELAY, BROWSER_TIMEOUT
from .database import Database
from .learning import StrategyLearner
from .models import RetrievalResult
from .storage import save_pdf, save_metadata, save_retrieval
from .adapters import PublisherRegistry
from .queue import ManualQueue

class Retriever:
    def __init__(self, db: Database, browser_session=None):
        self.db = db
        self.learner = StrategyLearner(db)
        self.registry = PublisherRegistry()
        self.browser_session = browser_session
        self.manual_queue = ManualQueue(db)

    def _is_pdf_response(self, response):
        content_type = response.headers.get("content-type", "").lower()
        return "application/pdf" in content_type or response.content[:4] == b"%PDF"

    def _candidate_urls(self, metadata):
        urls = []
        for u in metadata.get("fulltext_urls") or []:
            if u and u not in urls:
                urls.append(u)
        if metadata.get("url") and metadata["url"] not in urls:
            urls.append(metadata["url"])
        return urls

    def download_direct(self, doi, url, metadata):
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/pdf,*/*;q=0.8",
        }
        with httpx.Client(timeout=HTTP_TIMEOUT, follow_redirects=True, headers=headers) as c:
            r = c.get(url)
        if r.status_code >= 400:
            raise RuntimeError(f"HTTP {r.status_code}")
        if not self._is_pdf_response(r):
            raise RuntimeError(
                f"Response was not recognized as a PDF "
                f"(content-type={r.headers.get('content-type')})"
            )
        path = save_pdf(doi, r.content)
        save_metadata(doi, metadata)
        return path

    async def browser_retrieve(self, doi, landing_url, metadata, adapter):
        # Reuse one persistent authenticated context for the whole batch.
        owns_session = False
        if self.browser_session is None:
            from .browser import BrowserSession
            self.browser_session = BrowserSession()
            await self.browser_session.start(headless=False)
            owns_session = True

        page = await self.browser_session.new_page()
        try:
            await page.goto(
                landing_url,
                wait_until="domcontentloaded",
                timeout=BROWSER_TIMEOUT
            )

            # Publisher is determined again after DOI redirect/navigation.
            resolved_adapter = self.registry.get(
                page.url,
                metadata.get("publisher") or ""
            )
            plan = resolved_adapter.plan(
                page.url,
                metadata.get("publisher") or ""
            )

            await page.wait_for_timeout(plan.wait_after_load_ms)

            hrefs = []

            for selector in plan.selectors:
                try:
                    loc = page.locator(selector)
                    count = min(await loc.count(), 20)
                    for i in range(count):
                        try:
                            href = await loc.nth(i).get_attribute("href")
                            if href:
                                absolute = urljoin(page.url, href)
                                if absolute not in hrefs:
                                    hrefs.append(absolute)
                        except Exception:
                            pass
                except Exception:
                    pass

            try:
                anchors = page.locator("a[href]")
                count = min(await anchors.count(), 400)
                for i in range(count):
                    try:
                        href = await anchors.nth(i).get_attribute("href")
                    except Exception:
                        continue
                    if not href:
                        continue
                    absolute = urljoin(page.url, href)
                    low = absolute.lower()
                    if any(token in low for token in (
                        ".pdf", "/pdf", "/article-pdf/",
                        "/doi/pdf/", "/doi/epdf/", ".full.pdf"
                    )):
                        if absolute not in hrefs:
                            hrefs.append(absolute)
            except Exception:
                pass

            # Authenticated requests through the same browser context.
            for candidate in hrefs:
                try:
                    response = await self.browser_session.context.request.get(
                        candidate,
                        headers={"Accept": "application/pdf,*/*;q=0.8"},
                        timeout=BROWSER_TIMEOUT,
                    )
                    if response.ok:
                        body = await response.body()
                        content_type = (
                            response.headers.get("content-type") or ""
                        ).lower()
                        if body[:4] == b"%PDF" or "application/pdf" in content_type:
                            path = save_pdf(doi, body)
                            save_metadata(doi, metadata)
                            return path, candidate
                except Exception:
                    continue

            # Click likely controls and capture actual browser downloads.
            for selector in plan.selectors:
                try:
                    locator = page.locator(selector).first
                    if not await locator.is_visible(timeout=1000):
                        continue

                    async with page.expect_download(timeout=10000) as download_info:
                        await locator.click()
                    download = await download_info.value
                    temp = await download.path()

                    if temp:
                        content = Path(temp).read_bytes()
                        if content[:4] == b"%PDF":
                            path = save_pdf(doi, content)
                            save_metadata(doi, metadata)
                            return path, download.url
                except Exception:
                    continue

            raise RuntimeError(
                f"{resolved_adapter.name}: no PDF download exposed; "
                "manual intervention may be required."
            )

        finally:
            try:
                await page.close()
            except Exception:
                pass
            if owns_session:
                await self.browser_session.close()

    async def retrieve(self, metadata, dry_run=False):
        doi = metadata["doi"]
        landing = metadata.get("url") or metadata.get("oa_landing_url")
        adapter = self.registry.get(
            landing or "",
            metadata.get("publisher") or ""
        )
        domain = urlparse(landing).netloc.lower() if landing else "unknown"
        browser_method = f"{adapter.name}_browser"

        candidates = []

        if metadata.get("oa_pdf_url"):
            candidates.append((
                "oa_direct",
                metadata["oa_pdf_url"],
                urlparse(metadata["oa_pdf_url"]).netloc.lower()
            ))

        if landing:
            candidates.append((browser_method, landing, domain))

        for u in self._candidate_urls(metadata):
            low = u.lower()
            if u != landing and any(x in low for x in (
                ".pdf", "/pdf", "/article-pdf/", "/doi/pdf/",
                "/doi/epdf/", ".full.pdf"
            )):
                candidates.append((
                    "publisher_direct",
                    u,
                    urlparse(u).netloc.lower()
                ))

        seen = set()
        unique = []
        for item in candidates:
            key = (item[0], item[1])
            if key not in seen:
                seen.add(key)
                unique.append(item)
        candidates = unique

        if not candidates:
            reason = (
                "Metadata lookup returned no publisher or full-text URL; "
                "check that the DOI is complete and valid"
                if not metadata.get("source") else
                "No retrieval URL discovered from the available metadata"
            )
            result = RetrievalResult(
                doi=doi, status="failed",
                error=reason
            )
            self.db.record_retrieval(
                doi, "failed", error=result.error,
                publisher=metadata.get("publisher")
            )
            self.manual_queue.add(
                doi, landing,
                reason,
                metadata.get("publisher")
            )
            save_retrieval(doi, result.to_dict())
            return result

        methods = [m for m, _, _ in candidates]
        ranked = self.learner.rank(domain, methods)
        order = {m: i for i, m in enumerate(ranked)}
        candidates.sort(key=lambda x: order.get(x[0], 999))

        if dry_run:
            return RetrievalResult(
                doi=doi, status="planned",
                method=candidates[0][0],
                source_url=candidates[0][1],
                metadata=metadata
            )

        errors = []

        for method, url, method_domain in candidates:
            time.sleep(RETRIEVAL_DELAY)
            try:
                if method in {"oa_direct", "publisher_direct"}:
                    path = self.download_direct(doi, url, metadata)
                    source_url = url
                elif method == browser_method:
                    path, source_url = await self.browser_retrieve(
                        doi, url, metadata, adapter
                    )
                else:
                    raise RuntimeError(f"Unknown method: {method}")

                self.learner.record(method_domain, method, True)

                result = RetrievalResult(
                    doi=doi, status="success", method=method,
                    source_url=source_url, file_path=str(path),
                    metadata=metadata
                )
                self.db.record_retrieval(
                    doi, "success", method, source_url, str(path),
                    publisher=metadata.get("publisher"),
                    domain=method_domain
                )
                save_retrieval(doi, result.to_dict())
                return result

            except Exception as exc:
                error = str(exc)
                errors.append(f"{method}: {error}")
                self.learner.record(method_domain, method, False)
                self.db.record_retrieval(
                    doi, "failed", method, url, error=error,
                    publisher=metadata.get("publisher"),
                    domain=method_domain
                )

        result = RetrievalResult(
            doi=doi, status="failed",
            error=" | ".join(errors),
            metadata=metadata
        )

        self.manual_queue.add(
            doi,
            landing,
            result.error,
            metadata.get("publisher")
        )
        save_metadata(doi, metadata)
        save_retrieval(doi, result.to_dict())
        return result
