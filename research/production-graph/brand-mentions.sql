-- Only hit flags and temporary linkage keys leave the engine. Count each award once.
WITH flags AS (
    SELECT award, buyer, named, regexp_matches(labels,$mark) AS in_labels,
        regexp_matches(description,$mark) AS mentioned,
        regexp_matches(description,$product) AS with_product,
        regexp_matches(description,$exclude) AS excluded
    FROM eligible
)
SELECT award, buyer, bool_or(named) AS named, bool_or(in_labels) AS in_labels,
    bool_or(mentioned) AS mentioned, bool_or(with_product) AS with_product,
    bool_or(with_product AND NOT excluded) AS narrow
FROM flags
GROUP BY award, buyer
HAVING bool_or(mentioned OR in_labels)
