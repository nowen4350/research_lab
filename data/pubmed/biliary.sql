-- Abstracts dominate this projection. Zstd reduces repeated text substantially.
SET force_compression = 'zstd';
CREATE TABLE output.snapshot AS
SELECT id, credit, recipe_sha256 FROM source.snapshot;

-- Retain the text needed to replay the original searches over this topic only.
CREATE TABLE output.articles AS
SELECT pmid, year, scope, in_title, title, abstract, confidence, p_value,
       bayes, posterior_term, frequentist
FROM source.articles ORDER BY pmid;

CREATE TABLE output.methods AS
SELECT year, scope, confidence, p_value, bayes, posterior_term, frequentist, screened, papers
FROM source.methods;
