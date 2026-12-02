from dataclasses import replace

from scout.vacancy_ingestion.vacancy_ai_enrichment import enrich_vacancies


def enrich_adapter_result(connection_factory, result):
    return replace(
        result,
        vacancies=enrich_vacancies(connection_factory, result.vacancies),
    )


def enrich_crawl_result(connection_factory, result):
    return replace(
        result,
        observations=tuple(
            replace(
                page,
                vacancies=tuple(enrich_vacancies(connection_factory, page.vacancies)),
            )
            for page in result.observations
        ),
    )
