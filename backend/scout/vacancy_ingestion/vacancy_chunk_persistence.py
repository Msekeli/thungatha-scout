from datetime import UTC, datetime

from scout.persistence.extraction_run_repository import ExtractionRunRepository
from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.persistence.vacancy_repository import VacancyRepository


async def persist_vacancy_chunk(writer, chunk):
    now = datetime.now(UTC)
    with writer.factory() as connection, connection.transaction():
        repository = VacancyRepository(connection)
        if writer.insert_only:
            result = repository.insert_new_batch(
                writer.source["employer_id"],
                writer.source_id,
                writer.source["source_url"],
                chunk,
                now=now,
            )
            inserted, updated = result.inserted, 0
            freshness_excluded, unchanged = (
                result.excluded_freshness,
                result.skipped_existing,
            )
            writer.skipped_existing += result.skipped_existing
            writer.excluded_location += result.excluded_location
            writer.unknown_dates += result.unknown_dates
        else:
            freshness_excluded = sum(
                not is_vacancy_fresh(item.published_at, item.source_updated_at, now)
                for item in chunk
            )
            inserted, updated = repository.upsert_batch(
                writer.source["employer_id"],
                writer.source_id,
                writer.source["source_url"],
                chunk,
                now=now,
            )
            location_excluded = repository.excluded_location
            writer.excluded_location += location_excluded
            unchanged = (
                len(chunk) - freshness_excluded - location_excluded
                - inserted - updated
            )
        writer.received += len(chunk)
        writer.inserted += inserted
        writer.updated += updated
        writer.excluded_freshness += freshness_excluded
        writer.unchanged += unchanged
        ExtractionRunRepository(connection).update_progress(
            writer.run_id,
            writer.received,
            writer.inserted,
            writer.updated,
            writer.unchanged,
            writer.excluded_freshness,
        )
