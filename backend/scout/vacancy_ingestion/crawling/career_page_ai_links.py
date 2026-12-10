import re
from urllib.parse import urljoin, urlparse

_JOB_PATH = re.compile(
    r"/(?:job|jobs|vacancy|vacancies|position|positions|opening|openings|"
    r"opportunity|opportunities)(?:/|$)",
    re.I,
)
_SKIP = {"browse", "search", "list", "all"}


def candidate_job_links(selector, page_url):
    host, links, seen = urlparse(page_url).hostname, [], set()
    for anchor in selector.css("a[href]"):
        url = urljoin(page_url, anchor.attrib.get("href", ""))
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != host:
            continue
        if not _JOB_PATH.search(parsed.path):
            continue
        if parsed.path.rstrip("/").rsplit("/", 1)[-1].lower() in _SKIP:
            continue
        if url in seen:
            continue
        seen.add(url)
        label = " ".join(anchor.css("::text").getall()).strip()
        links.append({"url": url, "label": label[:180]})
    return links[:60]
