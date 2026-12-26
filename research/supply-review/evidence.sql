-- Rows remain traceable to the original use. All paths here are research leads.
CREATE OR REPLACE TEMP VIEW uses AS
SELECT l.sheet,l.row_no,u.end_use,l.code AS industry,m.material
FROM industry_links l JOIN end_uses u USING (sheet,row_no)
JOIN minerals_map m ON m.material =
  CASE WHEN l.sheet='T48-Phosphate Rock' THEN 'Phosphate' ELSE split_part(l.sheet,'-',2) END
WHERE length(l.code)=6;
CREATE OR REPLACE TEMP VIEW linked AS
SELECT DISTINCT industry,material FROM uses;
CREATE OR REPLACE TEMP VIEW compatible AS
SELECT f.period,f.code,f.material,f.description,f.unit,f.country,f.country_label,
       f.general,f.consumption
FROM flows f
WHERE EXISTS(SELECT 1 FROM flows a WHERE a.period='202412' AND f.code=a.code
             AND a.description=f.description AND a.unit=f.unit AND a.material=f.material);
CREATE OR REPLACE TEMP VIEW by_form AS
SELECT period,code,material,description,unit,countif(general>0) AS origins,
       sum(general)::BIGINT AS amount, max(general) AS high,
       arg_max(country_label,general ORDER BY country) AS leader,
       countif(general>0 AND country IS NULL) AS unassigned,
       sum(consumption)::BIGINT AS cleared, max(consumption) AS largest_cleared
FROM compatible GROUP BY period,code,material,description,unit
HAVING min(general)>=0 AND sum(general)>0;
