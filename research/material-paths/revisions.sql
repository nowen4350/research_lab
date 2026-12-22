WITH missing AS (
    SELECT DISTINCT sheet, code FROM base.industry_links
    ANTI JOIN prod.naics USING (code) WHERE length(code)=6
), paths AS (
    SELECT old_code AS code, new_code AS destination FROM rev.from_2012
    UNION
    SELECT a.old_code, b.new_code FROM rev.from_2007 a
    JOIN rev.from_2012 b ON a.new_code=b.old_code
    UNION
    SELECT a.old_code, c.new_code FROM rev.from_2002 a
    JOIN rev.from_2007 b ON a.new_code=b.old_code
    JOIN rev.from_2012 c ON b.new_code=c.old_code
), matches AS (
    SELECT m.sheet, m.code, count(DISTINCT n.code) AS n
    FROM missing m LEFT JOIN paths USING (code)
    LEFT JOIN prod.naics n ON n.code=paths.destination GROUP BY m.sheet, m.code
)
SELECT count(*) AS missing, countif(n=0) AS unresolved, countif(n=1) AS single_candidate,
       countif(n>1) AS several FROM matches
