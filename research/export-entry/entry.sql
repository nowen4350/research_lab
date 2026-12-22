-- Exploratory five-year transitions for the medical HS basket in medical-imports-v1.
WITH panel AS (
    SELECT country_id, year, product_hs92_code AS code, export_rca AS rca,
           distance, export_value
    FROM base.hs92_country_product_year_4
    WHERE product_hs92_code IN ('3002','3004','3005','3006','9018','9019','9021','9022','9402')
), at_risk AS (
    SELECT a.country_id, a.year, a.code, a.rca, a.distance,
           floor(10*a.rca) AS rca_band,
           CASE WHEN c.export_value < 1e10 THEN 1 WHEN c.export_value < 1e11 THEN 2 ELSE 3 END AS size_band,
           b.rca >= 1 AS crossed, b.export_value >= 1e6 AS substantial,
           prev.rca >= 1 AS prior_year
    FROM panel a JOIN base.hs92_country_year c USING (country_id, year)
    LEFT JOIN panel b ON a.country_id=b.country_id AND a.code=b.code AND b.year=a.year+5
    LEFT JOIN panel prev ON a.country_id=prev.country_id AND a.code=prev.code AND prev.year=a.year+4
    WHERE a.year IN (1999,2004,2009,2014,2019) AND a.rca>=0 AND a.rca<1
      AND a.distance IS NOT NULL AND c.export_value IS NOT NULL
), outcomes AS (
    SELECT a.*, test, CASE test WHEN 'cross' THEN crossed
           WHEN 'million' THEN crossed AND substantial
           WHEN 'sustained' THEN crossed AND prior_year END AS entered
    FROM at_risk a CROSS JOIN (VALUES ('cross'),('million'),('sustained')) tests(test)
    WHERE crossed IS NOT NULL AND (test!='sustained' OR prior_year IS NOT NULL)
), pairs AS (
    SELECT e.test,e.year,e.code,e.country_id,
           CASE WHEN e.distance<n.distance THEN 1 WHEN e.distance=n.distance THEN 0.5 ELSE 0 END AS close_win,
           CASE WHEN e.rca>n.rca THEN 1 WHEN e.rca=n.rca THEN 0.5 ELSE 0 END AS rca_win,
           e.rca_band=n.rca_band AS similar_rca, e.size_band=n.size_band AS similar_size
    FROM outcomes e JOIN outcomes n USING (test,year,code)
    WHERE e.entered AND NOT n.entered AND e.country_id<>n.country_id
), comparisons AS (
    SELECT p.*, adjustment FROM pairs p
    CROSS JOIN (VALUES ('1 product and year'), ('2 + RCA band'), ('3 + export size')) m(adjustment)
    WHERE adjustment LIKE '1%' OR (similar_rca AND (adjustment LIKE '2%' OR similar_size))
), by_entry AS (
    SELECT test, adjustment, year, code, country_id, count(*) AS n,
           sum(close_win) AS near_wins, sum(rca_win) AS rca_wins
    FROM comparisons GROUP BY ALL
), totals AS (
    SELECT test,count(*) AS eligible,countif(entered) AS entries FROM outcomes GROUP BY test
)
SELECT test, adjustment, (SELECT count(*) FROM at_risk) AS starting,
       eligible, entries, count(*) AS paired_entries, sum(n) AS pairs,
       round(sum(near_wins)*100/sum(n),2) AS closer_pct,
       round(sum(rca_wins)*100/sum(n),2) AS higher_rca_pct,
       round(avg(near_wins/n)*100,2) AS per_entry_closer,
       round(avg(rca_wins/n)*100,2) AS per_entry_rca
FROM by_entry JOIN totals USING(test)
GROUP BY test,adjustment,eligible,entries ORDER BY test,adjustment
