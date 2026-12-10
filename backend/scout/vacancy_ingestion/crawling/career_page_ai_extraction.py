import re
from urllib.parse import urljoin, urlparse

from pydantic import BaseModel, Field
from parsel import Selector

from scout.ai.ai_request import AIRequest
from scout.ai.ai_runtime import execute_ai_request
from scout.settings import Settings, get_settings
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy
from scout.vacancy_ingestion.crawling.career_page_html_fields import valid_title
_JOB_PATH = re.compile(
    r"/(?:job|jobs|vacancy|vacancies|position|positions|opening|openings|"
    r"opportunity|opportunities)(?:/|$)",
    re.I,
)


class ExtractedJob(BaseModel):
    title: str = Field(min_length=5, max_length=180)
    url: str
    location: str | None = None
    description: str | None = None
    evidence: str = Field(min_length=8, max_length=500)


class ExtractedJobs(BaseModel):
    vacancies: list[ExtractedJob] = Field(max_length=30)


def extract_vacancies_with_ai(
    html: str, page_url: str, settings: Settings | None = None
) -> list[NormalizedVacancy]:
    settings = settings or get_settings()
    if not settings.ai_enabled:
        return []
    selector = Selector(text=html)
    text = " ".join(selector.css("body ::text").getall())[:12000]
    links = _candidate_links(selector, page_url)
    if not text.strip() or not links:
        return []
    prompt = (
        "Extract only genuine vacancy listings represented by these page links. "
        "Do not invent jobs, titles, locations, descriptions or URLs. "
        "Return exact URLs from the supplied links and an exact evidence quote "
        "copied from the page text for each job. Exclude navigation and category "
        "links. If uncertain, return an empty vacancies list.\n"
        f"PAGE URL: {page_url}\nLINKS: {links}\nPAGE TEXT: {text}"
    )
    response = execute_ai_request(
        AIRequest(prompt, output_schema=ExtractedJobs, max_output_tokens=2048),
        settings,
    )
    source_urls = {item["url"] for item in links}
    jobs = []
    for item in response.structured_output.vacancies:
        if (
            item.url not in source_urls
            or item.evidence not in text
            or not valid_title(item.title)
            or item.title.casefold() not in item.evidence.casefold()
            or (
                item.location
                and item.location.casefold() not in item.evidence.casefold()
            )
        ):
            continue
        description = item.description
        if description and description.casefold() not in item.evidence.casefold():
            description = None
        jobs.append(
            NormalizedVacancy(
                external_job_id=item.url,
                title=item.title.strip(),
                description=description,
                location_text=item.location,
                department=None,
                office=None,
                application_url=item.url,
                published_at=None,
                source_updated_at=None,
                raw_payload={
                    "extraction_method": "ai_page_interpretation",
                    "evidence": item.evidence,
                    "page_url": page_url,
                    "provider": response.provider,
                    "model": response.model,
                },
            )
        )
    return jobs

def _candidate_links(selector, page_url):
    host = urlparse(page_url).hostname
    links = []
    for anchor in selector.css("a[href]"):
        url = urljoin(page_url, anchor.attrib.get("href", ""))
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != host:
            continue
        if not _JOB_PATH.search(parsed.path):
            continue
        if parsed.path.rstrip("/").rsplit("/", 1)[-1].lower() in {
            "browse", "search", "list", "all"
        }:
            continue
        label = " ".join(anchor.css("::text").getall()).strip()
        links.append({"url": url, "label": label[:180]})
    return links[:60]
