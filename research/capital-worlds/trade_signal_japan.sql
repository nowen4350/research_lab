-- Independent check from the raw text. Compare total imports to the previous
-- year directly, without constructing an outside gap or using the Python parser.
WITH raw AS (
    SELECT year::INTEGER AS y, hs, unit1, unit2, country::INTEGER = 304 AS usa,
        "Quantity2-Year"::BIGINT AS mass, "Quantity1-Year"::BIGINT AS pieces,
        "Value-Year"::BIGINT AS money,
        "Quantity2-Jan"::BIGINT + "Quantity2-Feb"::BIGINT + "Quantity2-Mar"::BIGINT AS q1,
        "Quantity2-Apr"::BIGINT + "Quantity2-May"::BIGINT + "Quantity2-Jun"::BIGINT AS q2,
        "Quantity2-Jul"::BIGINT + "Quantity2-Aug"::BIGINT + "Quantity2-Sep"::BIGINT AS q3,
        "Quantity2-Oct"::BIGINT + "Quantity2-Nov"::BIGINT + "Quantity2-Dec"::BIGINT AS q4
    FROM read_csv($paths, header=true, all_varchar=true, quote='"')
    WHERE unit2='KG' AND regexp_full_match(hs, '''[0-9]{9}''')
), lines AS (
    SELECT y, hs, unit1, unit2, sum(mass) AS kg, sum(pieces) AS n,
        sum(IF(usa,mass,0)) AS us, sum(IF(usa,money,0)) AS uv, sum(IF(usa,pieces,0)) AS un,
        sum(q1) AS a, sum(q2) AS b, sum(q3) AS c, sum(q4) AS d,
        sum(IF(usa,q1,0)) AS ua, sum(IF(usa,q2,0)) AS ub,
        sum(IF(usa,q3,0)) AS uc, sum(IF(usa,q4,0)) AS ud
    FROM raw GROUP BY ALL
), ledger AS (
    SELECT r.us*10 <= l.us*7 AS loss, r.kg >= l.kg AS full_kg,
        l.unit1='NO' AND l.un > 0 AND r.un*10 <= l.un*7 AS count_loss,
        r.n >= l.n AS full_no,
        ((r.ua>=l.ua OR r.a>=l.a) AND (r.ub>=l.ub OR r.b>=l.b) AND
         (r.uc>=l.uc OR r.c>=l.c) AND (r.ud>=l.ud OR r.d>=l.d)) AS each_quarter,
        ((r.ua>=l.ua OR r.a>=l.a) AND
         (r.ua+r.ub>=l.ua+l.ub OR r.a+r.b>=l.a+l.b) AND
         (r.ua+r.ub+r.uc>=l.ua+l.ub+l.uc OR r.a+r.b+r.c>=l.a+l.b+l.c)) AS year_to_date
    FROM lines AS l JOIN lines AS r USING (hs,unit1,unit2)
    WHERE l.y=2024 AND r.y=2025 AND l.us>=10000 AND l.uv>=10000
)
SELECT count(*) AS observed, countif(loss) AS loss, countif(loss AND full_kg) AS annual,
    countif(loss AND full_kg AND each_quarter) AS each,
    countif(loss AND full_kg AND year_to_date) AS cumulative,
    countif(loss AND count_loss) AS both_lost,
    countif(loss AND count_loss AND full_kg AND full_no) AS both_lost_kg1_no1,
    countif(loss AND count_loss AND NOT full_kg AND full_no) AS both_lost_kg0_no1,
    countif(loss AND count_loss AND full_kg AND NOT full_no) AS both_lost_kg1_no0,
    countif(loss AND count_loss AND NOT full_kg AND NOT full_no) AS both_lost_kg0_no0
FROM ledger
