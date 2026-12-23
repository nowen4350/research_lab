SELECT arxiv_id, filename
FROM read_parquet(?, filename=true)
WHERE regexp_matches(title || ' ' || coalesce(abstract, ''),
                     '(gas (turbines?|plants?)|combined.cycle|gas.fired)', 'i')
  AND regexp_matches(title || ' ' || coalesce(abstract, ''),
                     'data[ -]?cent(er|re)|lead times?|manufactur|supply chain|resource adequacy', 'i')
ORDER BY arxiv_id DESC
