import logging
import time

from extract import extract_data
from load import load_to_postgres
from transform import transform_data, write_quarantine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    start = time.perf_counter()
    raw_df = extract_data()
    valid_df, rejected_df, stats = transform_data(raw_df)

    quarantine_path = write_quarantine(rejected_df)
    loaded_rows = load_to_postgres(valid_df, "orders")
    elapsed = time.perf_counter() - start

    logger.info(
        "ETL metrics: rows_read=%d rows_loaded=%d rows_rejected=%d runtime_seconds=%.3f",
        stats.total_rows,
        loaded_rows,
        stats.rejected_rows,
        elapsed,
    )
    if stats.rejection_reasons:
        logger.info("Rejected rows by reason: %s", stats.rejection_reasons)
    if quarantine_path is not None:
        logger.info("Quarantined rejected rows to %s", quarantine_path)

    print("ETL completed successfully")


if __name__ == "__main__":
    main()
