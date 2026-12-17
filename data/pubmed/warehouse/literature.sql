-- One local scan. Cache small counts and the topic's text, never the full text corpus.
-- Gate the expensive expressions with cheap substrings on lower-case text.
CREATE TEMP MACRO topic(t) AS CASE
    WHEN contains(t, 'cholangiocarcinom') OR contains(t, 'cholangio-carcinom')
      OR contains(t, 'cholangio carcinom') OR contains(t, 'klatskin tum')
      OR CASE WHEN contains(t, 'bile') THEN
          regexp_matches(t, 'bile[- ]ducts?[- ](adeno)?(cancer|carcinom|malignan|neoplasm)')
          OR regexp_matches(t, '(cancer|carcinoma)s? of (the )?((intra|extra)hepatic |common |distal |hilar )?bile ducts?\b')
          ELSE false END
        THEN 'direct'
    WHEN CASE WHEN contains(t, 'biliary') THEN
        regexp_matches(t, 'biliary[- ](tract |tree )?(adeno)?(cancer|carcinom|malignan|neoplasm)')
        ELSE false END THEN 'broader'
END;

CREATE TEMP MACRO bayesian(t) AS (
    CASE WHEN contains(t, 'bayes') THEN
        regexp_matches(regexp_replace(t,
            'na[iï]ve[- ]bayes(ian)?|bayes(ian)?[- ]information[- ]criteri(on|a)|non[- ]?bayesian',
            ' ', 'g'), '\bbayesian(s|ism)?\b|\bbayes[- ]factors?\b')
    ELSE false END
);
CREATE TEMP MACRO posterior(t) AS (
    CASE WHEN contains(t, 'credible') OR contains(t, 'posterior') THEN
        regexp_matches(t, '\b(credible[- ]intervals?|posterior[- ](probabilit(y|ies)|distributions?))\b')
    ELSE false END
);
CREATE TEMP MACRO ci(t) AS (
    CASE WHEN contains(t, 'confidence') OR contains(t, '%') THEN
        regexp_matches(t, '\bconfidence[-\s\p{Zs}]+intervals?\b|\b(90|95|99)(\.0)?[\s\p{Zs}]*%[-\s\p{Zs}]*cis?\b')
    ELSE false END
);
CREATE TEMP MACRO p_test(t) AS (
    CASE WHEN contains(t, '=') OR contains(t, '<') OR contains(t, '>')
           OR contains(t, '≤') OR contains(t, '≥') THEN
        regexp_matches(t, '\bp([ -]?values?)?[\s\p{Zs}]*(<=?|>=?|=|≤|≥)[\s\p{Zs}]*(0?\.\d+|[01]\b)')
    ELSE false END
);

CREATE TEMP TABLE tags AS
WITH normalized AS (
    SELECT pmid, year, title, abstract,
           lower(coalesce(title, '')) AS heading, lower(coalesce(abstract, '')) AS body
    FROM src.articles
), searched AS (
    SELECT *, topic(heading) AS in_title, topic(body) AS in_abstract FROM normalized
), marked AS (
    SELECT *, CASE WHEN in_title = 'direct' OR in_abstract = 'direct' THEN 'direct'
                   ELSE coalesce(in_title, in_abstract) END AS scope
    FROM searched
)
SELECT pmid, year, scope, in_title, abstract IS NOT NULL AS has_abstract,
       CASE WHEN scope IS NOT NULL THEN title END AS title,
       CASE WHEN scope IS NOT NULL THEN abstract END AS abstract,
       ci(body) AS confidence, p_test(body) AS p_value,
       bayesian(body) AS bayes, posterior(body) AS posterior_term,
       CASE WHEN contains(body, 'frequentist') THEN regexp_matches(body, '\bfrequentists?\b')
            ELSE false END AS frequentist
FROM marked;

-- The metadata join needs no text columns from the big file.
CREATE TABLE articles AS
SELECT t.* EXCLUDE (has_abstract), a.journal, a.pmc, a.doi, a.publication_types,
       s.citing_pmids, p.pairs, p.flags
FROM (FROM tags WHERE scope IS NOT NULL) t
JOIN src.articles a USING (pmid)
LEFT JOIN src.studies s USING (pmid)
LEFT JOIN (SELECT pmid, count(*) AS pairs, count(signal) AS flags
           FROM src.reported_intervals GROUP BY pmid) p USING (pmid)
ORDER BY t.year, t.pmid;

-- Retain joint counts so overlapping markers can be queried without another scan.
CREATE TABLE methods AS
SELECT t.year, t.scope, t.confidence, t.p_value, t.bayes, t.posterior_term, t.frequentist,
       s.pmid IS NOT NULL AS screened, count(*) AS papers
FROM tags t LEFT JOIN src.studies s USING (pmid)
WHERE t.has_abstract AND t.year BETWEEN 1990 AND 2025
GROUP BY ALL;
CREATE TABLE snapshot AS
SELECT id, credit FROM src.snapshot;
