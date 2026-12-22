-- Raw codes keep withheld, unavailable and combined values apart from reported zero.
CREATE TEMP VIEW output AS
SELECT chapter, commodity, detail, unit, period, raw,
    CASE WHEN raw IN ('—', '0') THEN 'zero'
        WHEN raw = 'W' THEN 'withheld'
        WHEN regexp_full_match(raw, '[<>]?[0-9][0-9,.]*') THEN 'positive'
        ELSE 'unknown' END AS state
FROM base.minerals
WHERE country = 'United States' AND statistics = 'Production'
    AND section LIKE 'Salient%' AND period BETWEEN '2021' AND '2025';

CREATE TEMP VIEW series AS
SELECT chapter, commodity, detail, unit, list(state ORDER BY period) AS states,
    count(*) AS n, count(DISTINCT period) AS periods
FROM output GROUP BY ALL;
