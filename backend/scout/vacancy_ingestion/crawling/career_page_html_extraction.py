import re
from urllib.parse import urljoin, urlparse

from parsel import Selector

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.crawling.career_page_html_fields import (
    DESCRIPTION,
    LOCATION,
    labelled_text,
    text_content,
    valid_title,
)

_JOB_PATH = re.compile(
    r"/(?:job|jobs|vacancy|vacancies|position|positions|opening|openings|"
    r"opportunity|opportunities)(?:/|$)",
    re.I,
)
_SKIP_PATH = re.compile(r"/(?:jobs?|careers?|vacancies?)/?$", re.I)
_SKIP_ACTION = re.compile(r"/(?:browse|search|list|all)/?$", re.I)


def parse_html_vacancies(html: str, page_url: str) -> list[NormalizedVacancy]:
    selector, found = Selector(text=html), {}
    for anchor in selector.css("a[href]"):
        url = urljoin(page_url, anchor.attrib.get("href", "").strip())
        if not _is_job_link(url, page_url):
            continue
        card = _job_card(anchor)
        title = _card_title(card) or text_content(anchor)
        if not valid_title(title):
            continue
        key = url.split("#", 1)[0].rstrip("/")
        found.setdefault(key, _vacancy(card, title, url, page_url))
    return list(found.values())


def _job_card(anchor):
    query = (
        "ancestor::*[self::article or self::li or "
        "contains(translate(@class, 'JOB', 'job'), 'job') or "
        "contains(translate(@class, 'CARD', 'card'), 'card') or "
        "contains(translate(@class, 'POSITION', 'position'), 'position') or "
        "contains(translate(@class, 'VACANCY', 'vacancy'), 'vacancy') or "
        "@data-job][1]"
    )
    return anchor.xpath(query).get() or anchor.get()


def _card_title(card):
    node = Selector(text=card)
    for query in (
        "h1::text",
        "h2::text",
        "h3::text",
        "h4::text",
        "[itemprop='title']::text",
        "[class*='title']::text",
    ):
        value = node.css(query).get()
        if valid_title(value):
            return value.strip()
    return None


def _vacancy(card, title, url, page_url):
    node = Selector(text=card)
    return NormalizedVacancy(
        external_job_id=url,
        title=title.strip(),
        description=labelledtext_content(node, DESCRIPTION),
        location_text=labelledtext_content(node, LOCATION),
        department=None,
        office=None,
        application_url=url,
        published_at=None,
        source_updated_at=None,
        raw_payload={"extraction_method": "html_job_card", "page_url": page_url},
    )


def _is_job_link(url, page_url):
    parsed = urlparse(url)
    path = parsed.path
    return (
        parsed.scheme == "https"
        and parsed.hostname == urlparse(page_url).hostname
        and bool(_JOB_PATH.search(path))
        and not _SKIP_PATH.search(path)
        and not _SKIP_ACTION.search(path)
    )
