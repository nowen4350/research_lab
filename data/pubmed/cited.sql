-- A deliberately smaller population for text review. Never use as the screen denominator.
SET force_compression = 'zstd';
CREATE TABLE output.studies AS
SELECT pmid, year, citing_pmids, title, abstract
FROM source.studies WHERE citing_pmids >= 100 ORDER BY pmid;

CREATE TABLE output.reported_intervals AS
SELECT pmid, fragment, signal, approx_wald_p
FROM source.reported_intervals SEMI JOIN output.studies USING (pmid)
ORDER BY pmid;
