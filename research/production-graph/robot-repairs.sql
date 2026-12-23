-- One row per repair attempt in the category Vacuum. `robot` is a text match, not a verified model.
CREATE TEMP TABLE visits AS
SELECT *,
    regexp_matches(words, 'robot|roomba|roborock|braava|deebot|ecovacs|neato|saugrob|scooba') AS robot,
    regexp_matches(words, 'roomba|i-?robot') AS irobot,
    regexp_matches(lower(coalesce(problem, '')), 'batter|batterij|akku|accu') AS battery_text
FROM (
    SELECT data_provider || ' ' || country AS source, repair_status AS status, problem,
        try_cast(product_age AS DOUBLE) AS age,
        lower(concat_ws(' ', partner_product_category, brand, problem)) AS words
    FROM read_csv(?, all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
    WHERE product_category = 'Vacuum'
);
