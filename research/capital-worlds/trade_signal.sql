-- One year at a time. All sums are integer kilograms and US dollars.
-- Never pool the two evaluation markets into the other-destinations features.
WITH shipments AS MATERIALIZED (
    SELECT i, j, k, (v * 1000)::BIGINT AS usd, (q * 1000)::BIGINT AS kg
    FROM read_csv($filename, header = true, nullstr = ['', 'NA'], columns = {
        't':'INTEGER', 'i':'INTEGER', 'j':'INTEGER', 'k':'VARCHAR',
        'v':'DECIMAL(18,6)', 'q':'DECIMAL(18,6)'})
    WHERE CASE WHEN t = $year AND i > 0 AND j > 0 AND i <> j
                 AND regexp_full_match(k, '[0-9]{6}')
                 AND v > 0 AND v = round(v, 3)
                 AND (q IS NULL OR q > 0 AND q = round(q, 3))
               THEN true ELSE error('Unexpected BACI record or precision') END
), exporters AS (
    SELECT k, i, count(*) AS n, count(*) FILTER (kg IS NULL) AS gaps,
           sum(usd) FILTER (j NOT IN (156,392,842))::BIGINT AS elsewhere,
           sum(kg) FILTER (j NOT IN (156,392,842))::BIGINT AS elsewhere_kg,
           sum(usd) FILTER (j NOT IN (156,392,842) AND kg IS NULL)::BIGINT AS unweighed
    FROM shipments GROUP BY k, i
), world AS (
    SELECT k, sum(n)::BIGINT AS n, sum(gaps)::BIGINT AS gaps,
           sum(elsewhere) FILTER (i NOT IN (156,392,842))::BIGINT AS w_usd,
           sum(elsewhere_kg) FILTER (i NOT IN (156,392,842))::BIGINT AS w_kg,
           sum(unweighed) FILTER (i NOT IN (156,392,842))::BIGINT AS w_gap
    FROM exporters GROUP BY k
)
SELECT routes.k, routes.j, routes.i, routes.usd, routes.kg,
       coalesce(e.elsewhere, 0) AS other_usd, coalesce(e.elsewhere_kg, 0) AS other_kg,
       coalesce(e.unweighed, 0) AS other_gap, us.usd AS via_usd, us.kg AS via_kg,
       w.n, w.gaps, coalesce(w.w_usd, 0) AS w_usd, coalesce(w.w_kg, 0) AS w_kg,
       coalesce(w.w_gap, 0) AS w_gap
FROM shipments AS routes
JOIN exporters AS e USING (k, i)
JOIN world AS w USING (k)
LEFT JOIN shipments AS us ON us.k = routes.k AND us.i = 842 AND us.j = routes.i
WHERE routes.j IN (156, 392)
ORDER BY routes.k, routes.j, routes.i
