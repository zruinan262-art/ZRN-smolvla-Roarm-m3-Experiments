CREATE TEMP VIEW samples AS SELECT * FROM read_parquet(getvariable('parquet'));
WITH channels AS (
 SELECT 'state' AS kind, unnest("observation.state") AS value, generate_subscripts("observation.state", 1) AS joint FROM samples
 UNION ALL
 SELECT 'action', unnest(action), generate_subscripts(action, 1) FROM samples
)
SELECT kind, joint, min(value) FILTER (WHERE isfinite(value)) AS minimum,
 max(value) FILTER (WHERE isfinite(value)) AS maximum,
 avg(value) FILTER (WHERE isfinite(value)) AS mean,
 stddev_pop(value) FILTER (WHERE isfinite(value)) AS stddev_pop,
 count(*) FILTER (WHERE value IS NULL) AS nulls,
 count(*) FILTER (WHERE isnan(value)) AS nans,
 count(*) FILTER (WHERE isinf(value)) AS infs
FROM channels GROUP BY kind, joint ORDER BY kind, joint;
