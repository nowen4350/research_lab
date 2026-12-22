SELECT arxiv_id, filename
FROM read_parquet(?,filename=true)
WHERE
     (regexp_matches(title,'data[- ]?cent(er|re)s?|hyperscale|AI infrastruct|AI supercomput|GPU (fleets?|clusters?|power|utili[sz]ation)|AI clusters?|electricity demand','i') AND
      regexp_matches(title||' '||coalesce(abstract,''),'empirical|measure|power|demand|electri|energy|carbon|lifecycle|material|embodied|provision|grid|utilities|trace|inventory|capacity|concrete|aluminu|steel|copper|water|energiz','i')) OR
     (regexp_matches(title, 'AI|comput|GPU|deep learning|large language','i') AND regexp_matches(abstract,'embodied carbon|embodied impact|material demand|installed base|life.cycle assessment','i'))
