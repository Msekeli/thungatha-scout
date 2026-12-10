import re
from urllib.parse import urljoin, urlparse

from parsel import Selector

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy

_JOB_PATH = re.compile(
    r"/(?:job|jobs|vacancy|vacancies|position|positions|opening|openings|opportunity|opportunities)(?:/|$)",
    re.I,
)
_SKIP_PATH = re.compile(r"/(?:jobs?|careers?|vacancies?)/?$", re.I)
_LOCATION = ("location", "勤務地", "job-location", "joblocation")
_DESCRIPTION = ("description", "summary", "excerpt")


def parse_html_vacancies(html: str, page_url: str) -> list[NormalizedVacancy]:
    selector = Selector(text=html)
    found = {}
    for anchor in selector.css("a[href]"):
        href = anchor.attrib.get("href", "").strip()
        url = urljoin(page_url, href)
        path = urlparse(url).path
        if not _JOB_PATH.search(path) or _SKIP_PATH.search(path):
            continue
        if re.search(r"/(?:browse|search|list|all)/?$", path, re.I):
            continue
        if urlparse(url).scheme != "https":
            continue
        card = _job_card(anchor)
        title = _card_title(card) or _text(anchor)
        if not _valid_title(title):
            continue
        key = url.split("#", 1)[0].rstrip("/")
        found.setdefault(key, _vacancy(card, title, url, page_url))
    return list(found.values())


def _job_card(anchor):
    return (
        anchor.xpath(
            "ancestor::*[self::article or self::li or "
            "contains(translate(@class, 'JOB', 'job'), 'job') or "
            "contains(translate(@class, 'CARD', 'card'), 'card') or "
            "contains(translate(@class, 'POSITION', 'position'), 'position') or "
            "contains(translate(@class, 'VACANCY', 'vacancy'), 'vacancy') or "
            "@data-job][1]"
        ).get()
        or anchor.get()
    )


def _card_title(card):
    node = Selector(text=card)
    for selector in (
        "h1::text",
        "h2::text",
        "h3::text",
        "h4::text",
        "[itemprop='title']::text",
        "[class*='title']::text",
    ):
        value = node.css(selector).get()
        if _valid_title(value):
            return value.strip()
    return None


def _vacancy(card, title, url, page_url):
    node = Selector(text=card)
    location = _labelled_text(node, _LOCATION)
    description = _labelled_text(node, _DESCRIPTION)
    return NormalizedVacancy(
        external_job_id=url,
        title=title.strip(),
        description=description,
        location_text=location,
        department=None,
        office=None,
        application_url=url,
        published_at=None,
        source_updated_at=None,
        raw_payload={"extraction_method": "html_job_card", "page_url": page_url},
    )


def _labelled_text(node, labels):
    for value in node.css("[class], [data-testid], [itemprop]"):
        attrs = " ".join(value.attrib.values()).lower()
        if any(label in attrs for label in labels):
            text = _text(value)
            if text:
                return text[:4000]
    return None


def _text(node):
    return " ".join(
        part.strip() for part in node.css("::text").getall() if part.strip()
    )


def _valid_title(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    return 5 <= len(text) <= 180 and not re.search(
        r"^(apply|apply now|read more|view all|view role|view job|browse jobs|"
        r"learn more|search|login|register)$",
        text,
        re.I,
    )
