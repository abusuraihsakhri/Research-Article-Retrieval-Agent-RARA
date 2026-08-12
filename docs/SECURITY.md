# Security Notes

1. Never store institutional passwords in `.env`.
2. Never send passwords to an LLM.
3. Protect `data/browser_profile/`; it can contain authenticated session cookies.
4. Do not commit browser profiles, papers, database files, or `.env`.
5. Use only access that you are legitimately authorized to use.
6. The browser layer does not attempt CAPTCHA bypass or authentication circumvention.
7. Keep request rates conservative.
8. If your institution prohibits automated retrieval, do not use automation against that service.
9. For large-scale retrieval, check publisher/library terms and your institutional policies.
