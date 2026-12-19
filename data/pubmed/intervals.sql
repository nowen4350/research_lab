-- For recalculating scale and precision on the whole screen without article text.
SET force_compression = 'zstd';
CREATE TABLE output.studies AS
SELECT pmid, year, citing_pmids FROM source.studies ORDER BY pmid;

CREATE TABLE output.reported_intervals AS
SELECT pmid, fragment, estimate, ci_low, ci_high, p_value, signal, approx_wald_p
FROM source.reported_intervals ORDER BY pmid;
