CREATE TABLE output.snapshot AS SELECT id, credit FROM source.snapshot;
CREATE TABLE output.interval_cache AS
SELECT snapshot_id, recipe, pairs FROM source.interval_cache;

-- These are the inputs to the three published aggregate interval checks.
CREATE TABLE output.studies AS
SELECT pmid, year, citing_pmids FROM source.studies ORDER BY pmid;

CREATE TABLE output.reported_intervals AS
SELECT pmid, p_value, signal FROM source.reported_intervals ORDER BY pmid, p_value, signal;
