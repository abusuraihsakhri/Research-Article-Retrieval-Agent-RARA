import httpx
import ssl
import truststore
from .config import USER_AGENT, HTTP_TIMEOUT

def client() -> httpx.Client:
    return httpx.Client(
        timeout=HTTP_TIMEOUT,
        follow_redirects=True,
        verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/html, application/pdf;q=0.9, */*;q=0.8",
        },
    )
