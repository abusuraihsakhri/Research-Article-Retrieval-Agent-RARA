# Manual Intervention Queue

The manual queue is intentionally conservative.

A task is created when:
- no retrieval URL is available, or
- the known retrieval methods fail.

The task contains:
- DOI
- article URL
- publisher
- failure reason
- timestamp

`open-queue` uses the same persistent browser profile. The user performs any required authentication or other legitimate interaction manually.

After the user presses Enter, the agent retries the DOI using the authenticated browser context.

A task is resolved only after the retrieval succeeds, or the user explicitly marks it ignored.
