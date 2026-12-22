SELECT detail, raw, unit FROM base.minerals
WHERE commodity = 'Aluminum' AND country = 'United States'
  AND period = '2024' AND section LIKE 'Salient%'
  AND detail IN ('Production: Primary', 'Production: Secondary (from old scrap)',
                 'Exports: Crude and semi-fabricated products',
                 'Imports for consumption: Crude and semi-fabricated products')
ORDER BY detail;
