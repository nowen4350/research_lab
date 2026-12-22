WITH docs AS (
 SELECT pmid,abstract
 FROM articles
 WHERE regexp_matches(abstract, '(?i)radiologist|mammogra|chest radiograph')
 AND regexp_matches(abstract, '(?i)artificial intelligence|computer.aided|computer.assisted|\bCAD\b|\bAI\b|deep learning')
 AND regexp_matches(abstract, '(?i)second (look|read|review|pass|interpretation)|reread|re-read|read twice|two readings|interpreted twice|repeat(ed)? reading')
)
, screen AS (
SELECT * FROM docs WHERE regexp_matches(abstract,'(?i)control|unaided|without|unassist|placebo|random|twice')
)
SELECT pmid,(SELECT count(*) FROM screen) AS abstract_count FROM screen WHERE
 regexp_matches(abstract,'(?i)control group|control arm|placebo|sham|double unaided|without assistance twice|repeated unaided')
 OR regexp_matches(abstract,'(?is)unaided.{0,60}unaided|without.{0,45}without|unassisted.{0,70}unassisted|three times|third read|twice without|second unaided|second unassisted')
ORDER BY pmid
