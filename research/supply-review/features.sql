-- Stage one row per industry and material, regardless of the number of products or countries.
CREATE OR REPLACE TEMP VIEW hints AS
WITH forms AS (
    SELECT material, bool_or(2*high > amount) AS majority
    FROM by_form WHERE period=(SELECT comparison FROM window_dates) GROUP BY material
), named AS (
    SELECT DISTINCT psc,industry,material FROM mentions
)
SELECT h.psc,h.industry,count(DISTINCT f.material) AS materials,
       count(n.material)>0 AS mentioned, coalesce(bool_or(f.majority),false) AS majority
FROM (SELECT DISTINCT psc,industry FROM awards) h
LEFT JOIN linked l USING(industry)
LEFT JOIN forms f USING(material)
LEFT JOIN named n ON n.psc=h.psc AND n.industry=h.industry AND n.material=f.material
GROUP BY h.psc,h.industry;
CREATE OR REPLACE TEMP TABLE features AS
SELECT * FROM history JOIN hints USING(psc,industry) WHERE awards>=10;
