-- All three periods use July YTD minus April YTD. Reconstruct from the
-- published commodity totals before joining the country summaries.
WITH totals AS (
    SELECT hts, min(unit) AS unit, min(descr) AS descr,
        sum(CASE dt WHEN 2307 THEN volume WHEN 2304 THEN -volume END) AS t0,
        sum(CASE dt WHEN 2407 THEN volume WHEN 2404 THEN -volume END) AS t,
        sum(CASE dt WHEN 2507 THEN volume WHEN 2504 THEN -volume END) AS later,
        sum(CASE dt WHEN 2407 THEN dollars WHEN 2404 THEN -dollars END) AS v,
        sum(CASE dt WHEN 2507 THEN dollars WHEN 2504 THEN -dollars END) AS v_new
    FROM products
    WHERE dt % 100 <> 12 AND left(hts, 2) BETWEEN '01' AND '97'
      AND left(hts, 2) <> '93' AND left(hts, 4) NOT IN ('2825','8414','8415','8505')
    GROUP BY hts
    HAVING count(*) = 6 AND count(DISTINCT dt) = 6
      AND count(DISTINCT (unit, descr)) = 1 AND min(unit) IN ('NO', 'KG')
      AND least(t0, t) >= 1000
), annual AS (
    SELECT hts, min(unit) AS unit, min(descr) AS descr,
        sum(if(dt=2412,volume,-volume)) AS annual_gap
    FROM products WHERE dt%100=12
    GROUP BY hts HAVING count(DISTINCT dt)=2 AND count(DISTINCT (unit, descr)) = 1
), country AS (
    SELECT hts, cty,
        sum(CASE dt WHEN 2307 THEN volume WHEN 2304 THEN -volume ELSE 0 END) AS a,
        sum(CASE dt WHEN 2407 THEN volume WHEN 2404 THEN -volume ELSE 0 END) AS b,
        sum(CASE dt WHEN 2507 THEN volume WHEN 2504 THEN -volume ELSE 0 END) AS c,
        sum(CASE dt WHEN 2307 THEN dollars WHEN 2304 THEN -dollars ELSE 0 END) AS av,
        sum(CASE dt WHEN 2407 THEN dollars WHEN 2404 THEN -dollars ELSE 0 END) AS bv,
        sum(CASE dt WHEN 2507 THEN dollars WHEN 2504 THEN -dollars ELSE 0 END) AS cv
    FROM origins GROUP BY hts, cty
), focal AS (
    SELECT hts,
        sum(if(cty='5700', b, 0)) AS china,
        sum(if(cty='5700', c, 0)) AS after_china,
        sum(if(cty='5700', 0, greatest(a,b))) AS peaks,
        sum(if(cty='5700', 0, a)) AS other_old
    FROM country GROUP BY hts HAVING min(least(a,b,c,av,bv,cv)) >= 0
), readout AS (
    SELECT *, left(hts,4) AS heading, 4*china >= t AS exposed, 20*china <= t AS low_share,
        t-china AS outside, least(1,later/t) AS filled,
        10*after_china <= 7*china AS dropped,
        2*((later-after_china) - outside) < china-after_china AS missed,
        10*later <= 9*t AS down,
        2*annual_gap >= t-later AS remains
    FROM totals JOIN focal USING (hts) LEFT JOIN annual USING (hts, unit, descr)
), heads AS (
    SELECT unit, heading,
        median(filled) FILTER (WHERE exposed) AS hi,
        median(filled) FILTER (WHERE low_share) AS lo
    FROM readout GROUP BY unit, heading
), votes AS (
    SELECT unit, count(*) AS lower_n, countif(hi < lo) AS lower, countif(hi=lo) AS heading_ties
    FROM heads WHERE hi IS NOT NULL AND lo IS NOT NULL GROUP BY unit
), scores AS (
    SELECT unit, count(*) AS scored, countif(exposed) AS high, countif(exposed AND dropped) AS shock,
        countif(exposed AND dropped AND missed) AS short, shock AS short_n,
        countif(exposed AND dropped AND missed AND annual_gap IS NOT NULL) AS persistent_n,
        countif(exposed AND dropped AND missed AND remains) AS persistent,
        countif(exposed AND down) AS higher_n, countif(exposed AND down AND v_new>v) AS higher,
        avg(1-filled) FILTER (WHERE exposed) AS unchanged,
        avg(abs((china/2+outside)/t-filled)) FILTER (WHERE exposed) AS flat,
        avg(abs(least(1,(china/2+1.25*outside)/t)-filled)) FILTER (WHERE exposed) AS quarter,
        avg(abs(least(1,(china/2+greatest(other_old,outside))/t)-filled))
            FILTER (WHERE exposed) AS pooled,
        avg(abs(least(1,(china/2+peaks)/t)-filled)) FILTER (WHERE exposed) AS individual
    FROM readout GROUP BY unit
)
SELECT * FROM scores JOIN votes USING (unit) ORDER BY unit
