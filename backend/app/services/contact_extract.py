"""
Public business contacts on one web page, each with the evidence it came from.

Pure parsing, no network: `services/contact_scraper.py` fetches, this reads. A
contact is only reported when the page itself shows it — a mailto/tel link, the
visible text, or the page's own structured data (JSON-LD, microdata). Nothing
here guesses an address from a name pattern.

Phones are normalised for India first (the market we sell into): +91 numbers,
0-prefixed national numbers and 1800/1860 toll-free lines. A number written with
another country code is kept as written.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional
from urllib.parse import unquote, urljoin, urlparse

from bs4 import BeautifulSoup, Tag

EMAIL_RE = re.compile(r"(?<![\w.+%-])([A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,24})(?![\w-])")
# "info [at] acme [dot] in" — written for people to read, so it counts as published.
OBFUSCATED_EMAIL_RE = re.compile(
    r"([A-Za-z0-9][A-Za-z0-9._%+-]{0,63})\s*[\[\(\{]\s*at\s*[\]\)\}]\s*"
    r"([A-Za-z0-9-]+(?:\s*(?:[\[\(\{]\s*dot\s*[\]\)\}]|\.)\s*[A-Za-z0-9-]+)+)", re.I)
PHONE_RE = re.compile(r"(?<![\w/.:-])(\+?\s?\(?\d[\d\s().\-]{6,22}\d)(?![\w-])(?!/\D)")
PHONE_WORDS = re.compile(
    r"(phone|tel\b|tel\.|telephone|mobile|mob\b|mob\.|cell\b|call\b|call us|contact|whats\s?app|helpline|"
    r"toll[\s-]?free|landline|ph\b|ph\.|ph:|office|reach us|board ?line|📞|☎|✆)", re.I)
# Numbers that are not phone numbers, or phone numbers we must not use.
NOT_PHONE_WORDS = re.compile(
    r"(fax|gstin|gst\b|gst no|cin\b|cin:|pan\b|reg(istration)?\.? ?no|pin ?code|zip|a/c|account no|ifsc|invoice|"
    r"order (id|no)|udyam|msme|iso \d|licen[cs]e no|cert)", re.I)

FREEMAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "yahoo.in", "ymail.com", "rediffmail.com", "rediff.com",
    "hotmail.com", "outlook.com", "live.com", "msn.com", "icloud.com", "me.com", "aol.com", "protonmail.com",
    "proton.me", "zoho.com", "zohomail.com", "zohomail.in", "gmx.com", "mail.com", "yandex.com", "sify.com",
    "vsnl.com", "vsnl.net", "indiatimes.com",
}
PLACEHOLDER_DOMAINS = {
    "example.com", "example.org", "example.net", "example.in", "example.co.in", "domain.com", "yourdomain.com",
    "yourcompany.com", "company.com", "email.com", "test.com", "yoursite.com", "website.com", "mysite.com",
    "site.com", "xyz.com", "abc.com", "sample.com", "mailinator.com",
}
PLACEHOLDER_LOCALS = {
    "email", "youremail", "your.email", "yourname", "your.name", "name", "user", "username", "test", "example",
    "someone", "you", "john.doe", "johndoe", "jane.doe", "firstname.lastname", "first.last", "firstname", "abc", "xyz",
    "noreply", "no-reply", "donotreply", "do-not-reply",
}
# Addresses that belong to a website's software or host, not to the business.
THIRD_PARTY_DOMAINS = re.compile(
    r"(sentry|wixpress|wix\.com|godaddy|cloudflare|wordpress\.(com|org)|w3\.org|schema\.org|googleapis|gstatic|"
    r"jquery|bootstrap|squarespace|webflow|hostinger|bluehost|mailchimp|hubspot\.com|zendesk\.com)", re.I)
IMAGE_SUFFIX = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".css", ".js")

# Local parts that name a function, not a person.
ROLE_LOCALS = {
    "sales": "sales", "enquiry": "enquiries", "enquiries": "enquiries", "inquiry": "enquiries", "inquiries": "enquiries",
    "info": "general", "contact": "general", "contactus": "general", "hello": "general", "hi": "general",
    "mail": "general", "office": "general", "admin": "general", "connect": "general", "reach": "general",
    "query": "enquiries", "queries": "enquiries", "business": "sales", "bd": "sales", "biz": "sales",
    "marketing": "marketing", "partners": "sales", "partnerships": "sales", "team": "general",
    "support": "support", "help": "support", "care": "support", "customercare": "support", "service": "support",
    "services": "support", "feedback": "support", "hr": "hr", "careers": "hr", "career": "hr", "jobs": "hr",
    "recruitment": "hr", "accounts": "accounts", "billing": "accounts", "finance": "accounts",
}
# Words inside a local part that name a desk or an office rather than a person
# ("sports.officer", "coe.exam", "cfo", "purchase.dept").
ROLE_WORDS = re.compile(
    r"(officer|office|exam|coe|registrar|dean|principal|director|admission|placement|purchase|procurement|tender|"
    r"export|import|dispatch|desk|reception|helpdesk|grievance|complaint|legal|compliance|investor|media|press|"
    r"webmaster|dept|department|section|cell|centre|center|library|hostel|transport|security|events|training|"
    r"^cfo$|^ceo$|^cto$|^coo$|^md$|^gm$|^it$|^pr$|^ir$)")

PLACEHOLDER_NATIONAL = {"1234567890", "0123456789", "9876543210", "9999999999", "9898989898", "1231231234",
                        "0000000000", "1111111111", "9000000000", "9123456789"}

CONTACT_HINTS = ("contact", "reach-us", "reachus", "how-to-reach", "get-in-touch", "getintouch", "enquiry", "enquire",
                 "inquiry", "connect-with-us", "support", "locations", "offices")
TEAM_HINTS = ("team", "people", "leadership", "management", "founder", "directors", "board", "our-team")
ABOUT_HINTS = ("about", "company", "who-we-are", "whoweare", "profile", "overview")
SKIP_PATH = re.compile(r"(login|signin|sign-in|register|signup|cart|checkout|account|wp-admin|\.pdf$|\.jpe?g$|"
                       r"\.png$|\.zip$|\.docx?$|/tag/|/category/|/feed|/author/|javascript:)", re.I)


@dataclass
class Finding:
    kind: str                 # email | phone
    value: str                # lower-case email, or +E.164 phone
    display: str              # as the page wrote it
    extraction: str           # mailto | tel | visible_text | structured_data | embedded_data
    page_url: str
    page_kind: str            # home | contact | about | team | other
    snippet: str
    section: str = ""         # footer | header | ""
    person_name: Optional[str] = None  # stated by structured data (a Person)
    role: Optional[str] = None
    context: str = ""         # nearby text, used to match the lead's own person
    toll_free: bool = False

    def evidence(self) -> dict[str, Any]:
        return {"provider": "website_contact_scraper", "method": "website_scraping", "sourceUrl": self.page_url,
                "pageKind": self.page_kind, "section": self.section, "extraction": self.extraction,
                "snippet": self.snippet[:220]}

    def to_json(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in ("kind", "value", "display", "extraction", "page_url", "page_kind",
                                              "snippet", "section", "person_name", "role", "context", "toll_free")}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Finding":
        return cls(**{k: data.get(k) for k in ("kind", "value", "display", "extraction", "page_url", "page_kind",
                                                "snippet", "section", "person_name", "role", "context", "toll_free")})


@dataclass
class PageRead:
    findings: list[Finding] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)  # (absolute url, anchor text)
    title: str = ""
    site_names: list[str] = field(default_factory=list)  # og:site_name, JSON-LD Organization names
    text: str = ""
    js_rendered: bool = False
    protected_emails: int = 0  # Cloudflare-obfuscated addresses we did not decode


# ── Normalisation and filters ────────────────────────────────────────────────

def clean_email(raw: str) -> Optional[str]:
    email = unquote(raw or "").strip().strip(".,;:()<>[]{}\"'").lower()
    if email.startswith("mailto:"):
        email = email[7:]
    email = email.split("?", 1)[0]
    if not re.fullmatch(r"[a-z0-9][a-z0-9._%+-]{0,63}@(?:[a-z0-9-]+\.)+[a-z]{2,24}", email):
        return None
    local, domain = email.split("@", 1)
    if (domain in PLACEHOLDER_DOMAINS or local in PLACEHOLDER_LOCALS or email.endswith(IMAGE_SUFFIX)
            or "@2x" in email or THIRD_PARTY_DOMAINS.search(domain)
            or re.fullmatch(r"[0-9a-f]{20,}", local) or ".." in email):
        return None
    return email


def email_role(email: str) -> Optional[str]:
    raw = email.split("@", 1)[0].lower()
    local = re.sub(r"[^a-z]", "", raw)
    for word, role in ROLE_LOCALS.items():
        if local == word or (local.startswith(word) and len(local) - len(word) <= 3):
            return role
    if any(ROLE_WORDS.search(part) for part in re.split(r"[._+-]", raw) if part):
        return "department"
    return None


NAME_BEFORE = re.compile(r"(?:\b(?:dr|mr|mrs|ms|prof|shri|smt)\.?\s+)?((?:[A-Z][a-z]+\s+){1,2}[A-Z][a-z]+)\s*[:,\-–]?\s*$")


def named_owner(email: str, text_before: str) -> Optional[str]:
    """The person an address belongs to, when the page names them right before it and the address spells them.

    "Dr. Vijay Panchal vijaypanchal.cv@…" names Vijay Panchal; "Mr. Rajendra Solanki hr@…"
    names the head of a desk, not the owner of the mailbox, so it returns None.
    """
    match = NAME_BEFORE.search(text_before[-60:])
    if not match:
        return None
    name = match.group(1).strip()
    parts = [w.lower() for w in name.split()]
    local = re.sub(r"[^a-z]", "", email.split("@", 1)[0].lower())
    if len(parts) >= 2 and (parts[0] + parts[-1] in local or parts[-1] + parts[0] in local
                            or (parts[0] in local and len(parts[0]) >= 4)):
        return name
    return None


def _placeholder_digits(national: str) -> bool:
    if national in PLACEHOLDER_NATIONAL or len(set(national)) <= 2 or "000000" in national:
        return True
    ascending = "01234567890123456789"
    descending = "98765432109876543210"
    return any(national[i:i + 8] in ascending or national[i:i + 8] in descending for i in range(len(national) - 7))


def normalize_phone(raw: str) -> Optional[tuple[str, bool]]:
    """(+E.164, toll_free) for a phone written on an Indian or international page, else None.

    A number without a country code is read as Indian: that is who we sell to,
    and a foreign site almost always writes its country code.
    """
    text = unquote(raw or "").strip()
    if text.lower().startswith("tel:"):
        text = text[4:]
    text = re.split(r"[;,/]|\bext\b|\bx\d", text, maxsplit=1, flags=re.I)[0]
    if re.search(r"[A-Za-z]", text):
        return None
    has_plus = text.lstrip().startswith("+")
    digits = re.sub(r"\D", "", text)
    if digits.startswith("00"):
        digits, has_plus = digits[2:], True
    if not digits:
        return None
    if has_plus and not digits.startswith("91"):
        # Another country's number, kept as written.
        if not 8 <= len(digits) <= 15 or _placeholder_digits(digits[-10:]):
            return None
        return "+" + digits, False
    if has_plus or (len(digits) == 12 and digits.startswith("91")):
        rest = digits[2:]
    else:
        rest = digits[1:] if digits.startswith("0") else digits
    if re.fullmatch(r"18[06]0\d{6,7}", rest):
        # India toll-free (1800/1860): reachable only from inside India.
        return None if _placeholder_digits(rest[4:]) else ("+91" + rest, True)
    if len(rest) == 11 and rest.startswith("0"):
        rest = rest[1:]  # "+91 (0)79 ..." written with its trunk zero
    if len(rest) != 10 or rest[0] == "0" or _placeholder_digits(rest):
        return None
    return "+91" + rest, False


def page_kind(url: str, is_home: bool = False) -> str:
    path = urlparse(url).path.lower()
    if is_home or path in ("", "/", "/index.html", "/index.php", "/home"):
        return "home"
    if any(h in path for h in CONTACT_HINTS):
        return "contact"
    if any(h in path for h in TEAM_HINTS):
        return "team"
    if any(h in path for h in ABOUT_HINTS):
        return "about"
    return "other"


FRAME_ANCHOR = "(frame)"


def link_priority(url: str, anchor: str) -> Optional[int]:
    """Lower is read first; None means not worth reading for contacts."""
    if anchor == FRAME_ANCHOR:
        return 0
    path = urlparse(url).path.lower()
    text = anchor.lower()
    if SKIP_PATH.search(path):
        return None
    if any(h in path for h in CONTACT_HINTS) or re.search(r"\b(contact|reach us|get in touch|enquir|inquir)", text):
        return 0
    if any(h in path for h in TEAM_HINTS) or re.search(r"\b(team|leadership|people|management|founders?)\b", text):
        return 1
    if any(h in path for h in ABOUT_HINTS) or re.search(r"\babout\b", text):
        return 2
    return None


# ── Reading one page ─────────────────────────────────────────────────────────

def _block_text(tag: Tag, limit: int = 400) -> str:
    node: Any = tag
    for _ in range(4):
        parent = node.parent
        if parent is None or parent.name in ("body", "html", "[document]"):
            break
        node = parent
        if node.name in ("li", "tr", "p", "address", "article", "section", "td", "dd") or len(node.get_text(" ", strip=True)) > 80:
            break
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True))[:limit]


def _section(tag: Tag) -> str:
    for parent in tag.parents:
        if not isinstance(parent, Tag):
            continue
        marker = " ".join([parent.name or "", parent.get("id") or "", " ".join(parent.get("class") or [])]).lower()
        if parent.name == "footer" or "footer" in marker:
            return "footer"
        if parent.name == "header" or re.search(r"\b(header|topbar|top-bar)\b", marker):
            return "header"
    return ""


def _walk_ld(node: Any, person: Optional[str], out: list[tuple[str, str, Optional[str], Optional[str]]],
             names: list[str], depth: int = 0) -> None:
    """(kind, raw value, person name, role) for every contact in a JSON-LD tree."""
    if depth > 8:
        return
    if isinstance(node, list):
        for item in node[:50]:
            _walk_ld(item, person, out, names, depth + 1)
        return
    if not isinstance(node, dict):
        return
    raw_types = node.get("@type")
    types = [str(t).lower() for t in (raw_types if isinstance(raw_types, list) else [raw_types]) if t]
    name = node.get("name").strip() if isinstance(node.get("name"), str) else None
    if "person" in types:
        here = name or ""  # a person's own contact; "" when the page does not say who
    elif any("contactpoint" in t for t in types) or not types:
        here = person  # a contact point, or an untyped object, belongs to whoever holds it
    else:
        here = None  # an organisation, business or website: the company's contact
        if name and any(t in ("organization", "corporation", "localbusiness", "professionalservice", "store", "ngo")
                        or t.endswith("business") for t in types):
            names.append(name)
    role = node.get("contactType") if isinstance(node.get("contactType"), str) else None
    for key, kind in (("telephone", "phone"), ("email", "email")):
        values = node.get(key)
        for value in values if isinstance(values, list) else [values]:
            if isinstance(value, str) and value.strip():
                out.append((kind, value.strip(), here, role))
    for key, value in node.items():
        if key in ("telephone", "email"):
            continue
        if isinstance(value, (dict, list)):
            _walk_ld(value, here, out, names, depth + 1)


def read_page(html: str, url: str, *, is_home: bool = False, site_domain: str = "") -> PageRead:
    soup = BeautifulSoup(html, "html.parser")
    kind = page_kind(url, is_home)
    result = PageRead()
    result.title = (soup.title.get_text(" ", strip=True) if soup.title else "")[:200]
    og = soup.find("meta", attrs={"property": "og:site_name"})
    if og and og.get("content"):
        result.site_names.append(og["content"].strip())

    found: list[Finding] = []

    def add(kind_: str, raw: str, extraction: str, snippet: str, *, context: str = "", section: str = "",
            person: Optional[str] = None, role: Optional[str] = None) -> None:
        if kind_ == "email":
            email = clean_email(raw)
            if email:
                if person is None and extraction in ("visible_text", "mailto") and raw.strip() in context:
                    person = named_owner(email, context.split(raw.strip())[0])
                found.append(Finding("email", email, raw.strip()[:120], extraction, url, kind, snippet, section,
                                     person, role or email_role(email), context))
        else:
            normal = normalize_phone(raw)
            if normal:
                found.append(Finding("phone", normal[0], raw.strip()[:120], extraction, url, kind, snippet, section,
                                     person, role, context, toll_free=normal[1]))

    # Structured data first: the page states outright whose contact it is.
    for script in soup.find_all("script", attrs={"type": re.compile("ld\\+json", re.I)}):
        try:
            data = json.loads(script.string or script.get_text() or "")
        except (ValueError, TypeError):
            continue
        contacts: list[tuple[str, str, Optional[str], Optional[str]]] = []
        _walk_ld(data, None, contacts, result.site_names)
        for kind_, raw, person, role in contacts:
            who = f"{person}: " if person else ""
            add(kind_, raw, "structured_data", f"JSON-LD {who}{raw}", person=person, role=role)
    for tag in soup.find_all(attrs={"itemprop": re.compile(r"^(telephone|email)$", re.I)}):
        raw = tag.get("content") or tag.get("href") or tag.get_text(" ", strip=True)
        scope = tag.find_parent(attrs={"itemscope": True})
        person = None
        if scope is not None and "person" in str(scope.get("itemtype", "")).lower():
            name_tag = scope.find(attrs={"itemprop": "name"})
            person = name_tag.get_text(" ", strip=True) if name_tag else None
        kind_ = "phone" if tag.get("itemprop", "").lower() == "telephone" else "email"
        add(kind_, raw, "structured_data", f"microdata {tag.get('itemprop')}: {raw}"[:220], person=person,
            context=_block_text(tag))

    result.protected_emails = len(soup.select('a[href*="/cdn-cgi/l/email-protection"], .__cf_email__'))

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        lower = href.lower()
        if lower.startswith("mailto:"):
            block = _block_text(anchor)
            add("email", href[7:], "mailto", block[:220], context=block, section=_section(anchor))
        elif lower.startswith("tel:"):
            block = _block_text(anchor)
            label = f"{anchor.get_text(' ', strip=True)} {block[:50]}".lower()
            if "fax" in label and not re.search(r"(phone|tel|mobile|call)", label):
                continue
            add("phone", href, "tel", block[:220], context=block, section=_section(anchor))
        elif not lower.startswith(("javascript:", "#", "whatsapp:", "sms:")):
            result.links.append((urljoin(url, href).split("#")[0], anchor.get_text(" ", strip=True)[:80]))

    # A frameset homepage ("futurrizon.com" shows ai.futurrizon.com in a frame) has its
    # content on the framed page; the scraper follows it when it is the same company's site.
    for frame in soup.find_all(["frame", "iframe"], src=True):
        result.links.append((urljoin(url, frame["src"].strip()).split("#")[0], FRAME_ANCHOR))

    script_text = " ".join(s.get_text(" ") for s in soup.find_all("script")
                           if "ld+json" not in str(s.get("type", "")).lower())[:400000]
    footer_text = " ".join(re.sub(r"\s+", " ", f.get_text(" ", strip=True)) for f in soup.select(
        "footer, [id*=footer], [class*=footer]"))[:20000]
    for tag in soup(["script", "style", "noscript", "template", "svg", "iframe"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ")).strip()
    result.text = text[:60000]
    # Little text, plus the marks of a page assembled in the browser: an empty app root,
    # a "please enable JavaScript" notice, or several scripts carrying the content.
    result.js_rendered = len(text) < 300 and bool(
        re.search(r'id=["\'](root|app|__next|__nuxt|___gatsby)["\']|ng-version|data-reactroot|enable javascript',
                  html, re.I)
        or html.lower().count("<script") >= 3)

    for match in EMAIL_RE.finditer(text):
        start = max(0, match.start() - 90)
        snippet = text[start:match.end() + 90]
        add("email", match.group(1), "visible_text", snippet, context=text[max(0, match.start() - 250):match.end() + 250],
            section="footer" if match.group(1) in footer_text else "")
    for match in OBFUSCATED_EMAIL_RE.finditer(text):
        domain = re.sub(r"\s*[\[\(\{]\s*dot\s*[\]\)\}]\s*", ".", match.group(2), flags=re.I).replace(" ", "")
        raw = f"{match.group(1)}@{domain}"
        snippet = text[max(0, match.start() - 90):match.end() + 90]
        add("email", raw, "visible_text", snippet, context=snippet)
    for match in PHONE_RE.finditer(text):
        raw = match.group(1).strip()
        before = text[max(0, match.start() - 60):match.start()]
        near = before[-30:]
        if NOT_PHONE_WORDS.search(near):
            continue
        words = list(PHONE_WORDS.finditer(before))
        if not words and not raw.startswith("+"):
            continue
        if words and "fax" in before[words[-1].end():].lower():
            continue
        snippet = text[max(0, match.start() - 90):match.end() + 60]
        add("phone", raw, "visible_text", snippet, context=text[max(0, match.start() - 250):match.end() + 250],
            section="footer" if raw in footer_text else "")

    # A page built in the browser carries its content in script data. Only values
    # labelled as a phone, or emails on the site's own domain, are taken from it.
    if result.js_rendered and script_text:
        for match in re.finditer(r'"(?:telephone|phone|phoneNumber|phone_number|mobile|contactNumber)"\s*:\s*"([^"]{6,30})"',
                                 script_text):
            add("phone", match.group(1), "embedded_data", f"page data: {match.group(0)[:120]}")
        if site_domain:
            for match in EMAIL_RE.finditer(script_text):
                if match.group(1).lower().endswith("@" + site_domain) or match.group(1).lower().endswith("." + site_domain):
                    add("email", match.group(1), "embedded_data", f"page data: {match.group(1)}")

    result.findings = _dedupe_on_page(found)
    return result


EXTRACTION_RANK = {"structured_data": 0, "mailto": 1, "tel": 1, "visible_text": 2, "embedded_data": 3}


def _dedupe_on_page(findings: Iterable[Finding]) -> list[Finding]:
    """One finding per value per page: the strongest way it was shown, keeping a person name if any had one."""
    best: dict[tuple[str, str], Finding] = {}
    for f in findings:
        key = (f.kind, f.value)
        current = best.get(key)
        if current is None or EXTRACTION_RANK[f.extraction] < EXTRACTION_RANK[current.extraction]:
            if current is not None:
                f.person_name = f.person_name or current.person_name
                f.role = f.role or current.role
                f.section = f.section or current.section
            best[key] = f
        else:
            current.person_name = current.person_name or f.person_name
            current.role = current.role or f.role
            current.section = current.section or f.section
    return list(best.values())
