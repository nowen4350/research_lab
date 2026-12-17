-- Match trial numbers in text independently of registry-side links. No date restriction.
WITH mentions AS (
  SELECT pmid, unnest(regexp_extract_all(
      coalesce(title, '') || ' ' || coalesce(abstract, ''),
      '(?i)\bNCT\s?([0-9]{8})\b', 1
  )) AS digits
  FROM articles
  WHERE regexp_matches(title, 'nct', 'i') OR regexp_matches(abstract, 'nct', 'i')
)
SELECT DISTINCT 'NCT' || digits AS nct, pmid
FROM mentions
SEMI JOIN (SELECT unnest(?) AS nct) wanted ON 'NCT' || digits = wanted.nct
ORDER BY 1, 2;
