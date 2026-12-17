-- Generate a mixed reading list. A match prompts a check of the methods.
-- Fixed patterns let DuckDB compile each expression once. Unnest retains
-- multiple signals for one paper without a cross join over the abstracts.
WITH eligible AS MATERIALIZED (
    SELECT pmid, year, citing_pmids, title, abstract
    FROM studies
    WHERE citing_pmids >= 100
), matched AS (
    SELECT pmid, year, citing_pmids, title, unnest([
        CASE WHEN regexp_matches(abstract,
            'we (did not|could not|were unable to) (fully )?(adjust|control|account) for|' ||
            '(data|information) (on|regarding) [^.]{1,70}(were|was|are) (unavailable|not available)|' ||
            '(limitation|limitations)[^.]{0,70}lack of (information|data)', 'i')
            THEN 'Missing information' END,
        CASE WHEN regexp_matches(abstract,
            'confounding by indication|indication bias|channel(l)?ing bias', 'i')
            THEN 'Confounding by indication' END,
        CASE WHEN regexp_matches(abstract,
            'sibling (comparison|control)|within[- ]family|familial confounding', 'i')
            THEN 'Family comparison' END,
        CASE WHEN regexp_matches(abstract,
            'healthy[- ](user|vaccinee|adherer|volunteer|worker) (bias|effect)|healthy[- ]adherer', 'i')
            THEN 'Healthy user selection' END,
        CASE WHEN regexp_matches(abstract,
            'reverse caus(ation|ality)|protopathic bias', 'i')
            THEN 'Potential reverse causation' END,
        CASE WHEN regexp_matches(abstract,
            '(attenuated|disappeared|no longer (statistically )?significant) (after|when|following)', 'i')
            THEN 'Adjustment changed the estimate' END,
        CASE WHEN regexp_matches(abstract,
            '(residual|unmeasured|uncontrolled) confounding', 'i')
            THEN 'Residual confounding' END
    ]) AS label
    FROM eligible
)
SELECT label, pmid, year, citing_pmids, title
FROM matched
WHERE label IS NOT NULL
QUALIFY row_number() OVER (PARTITION BY label ORDER BY citing_pmids DESC, pmid) <= 4
ORDER BY label, citing_pmids DESC, pmid
