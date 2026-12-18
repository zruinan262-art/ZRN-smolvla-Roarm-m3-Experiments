import argparse
import csv
import json
from pathlib import Path

import duckdb


def audit(parquet, output):
    with duckdb.connect() as db:
        db.execute("SET VARIABLE parquet = ?", [str(parquet)])
        rows = db.execute(Path(__file__).with_name("dataset.sql").read_text())
        fields = [field[0] for field in rows.description]
        stats = [dict(zip(fields, row)) for row in rows.fetchall()]
        schema = db.execute("DESCRIBE samples").fetchall()
        summary = db.execute("""
          SELECT count(DISTINCT episode_index), count(*),
                 list_sort(list(DISTINCT length("observation.state"))),
                 list_sort(list(DISTINCT length(action))),
                 count(*) FILTER (WHERE episode_index IS NULL OR frame_index IS NULL OR
                   timestamp IS NULL OR NOT isfinite(timestamp)),
                 count(*) FILTER (WHERE "observation.state" IS NULL OR action IS NULL)
          FROM samples
        """).fetchone()
        query = """
          WITH ordered AS (
            SELECT episode_index, frame_index,
                   row_number() OVER w - 1 AS expected_index,
                   timestamp - lag(timestamp) OVER w AS step,
                   abs(timestamp - frame_index / 20.0) AS timing_error
            FROM samples WINDOW w AS (PARTITION BY episode_index ORDER BY frame_index)
          )
          SELECT count(*) FILTER (WHERE frame_index != expected_index),
                 count(*) FILTER (WHERE abs(step - 0.05) > 0.0001),
                 max(abs(step - 0.05)), max(timing_error) FROM ordered
        """
        timing = db.execute(query).fetchone()
        output.mkdir(parents=True, exist_ok=True)
        with (output / "joint-stats.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(stats)
        report = dict(zip(("episodes","frames","state_dimensions","action_dimensions",
                           "invalid_indices_or_time","null_vectors"), summary))
        report.update(schema=schema, joints=stats, frequency_hz=20,
                      frame_index_errors=timing[0], interval_errors=timing[1],
                      max_interval_error_s=timing[2], max_timestamp_error_s=timing[3])
        (output / "duckdb.json").write_text(json.dumps(report, indent=2, allow_nan=False))
        (output / "timing-query.sql").write_text(query)
        if (not summary[0] or summary[2:4] != ([6], [6]) or any(summary[4:]) or
                any(timing[:2]) or any(s[name] for s in stats for name in ("nulls","nans","infs"))):
            raise ValueError("Dataset integrity checks failed")
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("parquet", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(audit(args.parquet, args.output)["frames"])
