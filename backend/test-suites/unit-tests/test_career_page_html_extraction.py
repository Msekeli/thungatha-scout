from scout.vacancy_ingestion.crawling.career_page_html_extraction import (
    parse_html_vacancies,
)


def test_extracts_job_cards_with_title_location_and_description():
    html = """
    <article class="job-card">
      <h3>Senior Software Engineer</h3>
      <p class="job-location">Cape Town, Western Cape</p>
      <p class="job-description">Build reliable systems.</p>
      <a href="/jobs/123">View role</a>
    </article>
    """
    jobs = parse_html_vacancies(html, "https://example.com/careers")

    assert len(jobs) == 1
    assert jobs[0].title == "Senior Software Engineer"
    assert jobs[0].location_text == "Cape Town, Western Cape"
    assert jobs[0].description == "Build reliable systems."
    assert jobs[0].external_job_id == "https://example.com/jobs/123"
    assert jobs[0].raw_payload["extraction_method"] == "html_job_card"


def test_ignores_navigation_and_listing_links():
    html = """
    <nav><a href="/jobs">Jobs</a><a href="/careers">Careers</a></nav>
    <a href="/about">About our company</a>
    <a href="/jobs/browse">Browse jobs</a>
    """
    assert parse_html_vacancies(html, "https://example.com/careers") == []


def test_deduplicates_job_links_and_rejects_non_https():
    html = """
    <article><h2>Data Analyst</h2><a href="/job/42">Apply</a></article>
    <article><h2>Data Analyst</h2><a href="/job/42">Details</a></article>
    <article><h2>Unsafe Role</h2>
      <a href="http://example.com/job/43">Apply</a></article>
    """
    jobs = parse_html_vacancies(html, "https://example.com/careers")
    assert len(jobs) == 1
    assert jobs[0].title == "Data Analyst"


def test_generic_parser_leaves_external_ats_links_for_adapter_routing():
    html = """
    <article><h2>Platform Engineer</h2>
      <a href="https://jobs.lever.co/example/123">View role</a>
    </article>
    """
    assert parse_html_vacancies(
        html, "https://employer.example/careers"
    ) == []
