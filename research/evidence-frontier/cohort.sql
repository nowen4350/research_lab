-- Title-based discovery keeps coverage comparable as availability of abstracts changes.
-- A record may match multiple subjects. Report each subject separately.
WITH candidates AS (
    SELECT pmid, year, lower(title) AS t FROM articles
    WHERE year BETWEEN 1980 AND 2026 AND title IS NOT NULL
), tagged AS MATERIALIZED (
    SELECT pmid, year,
        (contains(t, 'mammogra') OR (contains(t, 'breast') AND
          (contains(t, 'screening') OR contains(t, 'dense breast')))) AS breast,
        (contains(t, 'cholangiocarcinom') OR contains(t, 'cholangio-carcinom')
         OR contains(t, 'klatskin tum') OR (
          (contains(t, 'biliary') OR contains(t, 'bile duct')) AND
          regexp_matches(t, 'cancer|carcinom|neoplasm|malignan|tumou?r'))) AS biliary,
        ((contains(t, 'pylori') OR contains(t, 'helicobacter')) AND
         (contains(t, 'gastric') OR contains(t, 'stomach')) AND
         regexp_matches(t, 'cancer|carcinom|neoplasm|malignan|tumou?r')) AS gastric,
        (contains(t, 'value of') AND
          regexp_matches(t, 'value of (perfect |partial |sample |additional |clinical |individual |further |imperfect |research |new |diagnostic |health ){0,3}information\b')) AS voi
    FROM candidates
    WHERE breast OR biliary OR gastric OR voi
)
SELECT a.pmid, c.year, c.breast, c.biliary, c.gastric, c.voi, a.title, a.abstract, a.doi,
       a.publication_types, a.reference_pmids
FROM tagged c JOIN articles a USING (pmid);
