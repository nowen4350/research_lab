SELECT arxiv_id, filename
FROM read_parquet(?,filename=true)
WHERE
    (regexp_matches(title||' '||coalesce(abstract,''),'(B200|B300|GB200|GB300|Blackwell|NVL72)','i')
     AND regexp_matches(title||' '||coalesce(abstract,''),'watt|power draw|measured power|power consumption|power measurement|power characterization|energy consumption|training power','i'))
 OR (regexp_matches(title||' '||coalesce(abstract,''),'gas turbine','i')
     AND regexp_matches(title||' '||coalesce(abstract,''),'lead.time|supply chain|commissioning|manufacturing capacity','i'))
ORDER BY arxiv_id DESC
