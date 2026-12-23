"""Small guardrail layer: validate what goes in, what the agents fetch, and how untrusted text is framed."""

import ipaddress
import socket
from urllib.parse import urlparse


class GuardrailError(Exception):
    """Raised when input or a tool call is blocked."""


# ==================== 1. input guardrail ====================

MAX_TOPIC_CHARS = 200
MIN_TOPIC_CHARS = 3

INJECTION_PHRASES = (
    "ignore previous",
    "ignore all previous",
    "disregard the above",
    "system prompt",
    "reveal your instructions",
    "you are now",
)


def check_topic(topic: str) -> str:
    """Validate the user supplied research topic. Returns the cleaned topic."""
    topic = (topic or "").strip()

    if len(topic) < MIN_TOPIC_CHARS:
        raise GuardrailError("Topic is too short.")
    if len(topic) > MAX_TOPIC_CHARS:
        raise GuardrailError(f"Topic is too long (max {MAX_TOPIC_CHARS} characters).")

    lowered = topic.lower()
    for phrase in INJECTION_PHRASES:
        if phrase in lowered:
            raise GuardrailError("Topic looks like a prompt injection attempt.")

    return topic


# ==================== 2. URL guardrail (SSRF) ====================

BLOCKED_PORTS = {22, 25, 3306, 5432, 6379, 27017} #blocks access to our machines ports 
#  22 - SSH, 25 - SMTP, 3306 - MySQL, 5432 - Postgresql, 6379-Redis, 27017 - MongoDB 

def check_url(url: str) -> None:
    """Block anything that is not a plain public http(s) page.

    The LLM picks the URL from scraped web text, so an attacker could point it at
    localhost or a cloud metadata endpoint. Resolve the host first and refuse private IPs.
    """
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise GuardrailError(f"Unsupported URL scheme '{parsed.scheme}'. Only http/https allowed.")
    if not parsed.hostname:
        raise GuardrailError("URL has no host.")
    if parsed.port in BLOCKED_PORTS:
        raise GuardrailError(f"Port {parsed.port} is not allowed.")

    try:
        addrinfo = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        raise GuardrailError(f"Could not resolve host '{parsed.hostname}'.")

    for *_, sockaddr in addrinfo:
        ip = ipaddress.ip_address(sockaddr[0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise GuardrailError(f"'{parsed.hostname}' resolves to an internal address.")


# ==================== 3. untrusted content guardrail ====================

def wrap_untrusted(tag: str, body: str) -> str:
    """Put untrusted text inside an XML block the model is told not to obey."""
    # escaping stops scraped text from closing the tag early and breaking out of the data block
    body = str(body).replace("<", "&lt;").replace(">", "&gt;")
    return f"<{tag}>\n{body}\n</{tag}>"
