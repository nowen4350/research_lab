-- Include every candidate notice in the snapshot, regardless of citation count.
SET force_compression = 'zstd';
CREATE TABLE output.articles AS
SELECT pmid, title, doi, publication_types FROM source.articles
WHERE list_has_any(publication_types, ['Published Erratum', 'Retraction of Publication'])
ORDER BY pmid;
