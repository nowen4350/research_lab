-- Show candidates only. A release link requires reading the paper.
SELECT pmid, scope FROM articles
WHERE year = 2025 AND abstract IS NOT NULL AND (bayes OR posterior_term)
  AND regexp_matches(lower(concat_ws(' ', title, abstract)),
      '\b(bapc|age[-\s\p{Zs}‐‑–—]+period[-\s\p{Zs}‐‑–—]+cohort)\b')
ORDER BY pmid;
