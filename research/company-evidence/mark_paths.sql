-- Compare independent name sources. A normalized string hit stays a lead.
CREATE TABLE us_titles AS
SELECT DISTINCT k,sn FROM parties WHERE co='US' AND addr='US' AND role>='30' AND length(k)>=6;

CREATE TABLE vendor_parents AS
SELECT v.*,d.lei,r.authority,r.registration_status
FROM vendors v JOIN directory d ON (v.pk,'CN')=(d.k,d.co)
JOIN reg.lei2 r ON r.lei=d.lei
WHERE v.country IN ('US','USA') AND v.k<>v.pk;

CREATE TABLE reported AS
SELECT DISTINCT v.src,v.k,v.pk,v.seller,v.lei,u.sn FROM vendor_parents v JOIN us_titles u USING(k);

CREATE TABLE links AS
SELECT DISTINCT r.co,r.k,d.lei,d.choices,r.sn,r.original,r.registrant,r.later,
       g.authority,g.registration_status
FROM roles r LEFT JOIN directory d USING(co,k) LEFT JOIN reg.lei2 g USING(lei);

CREATE TABLE applicants AS
SELECT DISTINCT b.co,d.lei,g.parent FROM baseline b JOIN directory d USING(co,k)
JOIN groups g ON d.lei=g.child;

CREATE TABLE ip_keys AS
SELECT firm(applicant) AS k,count(DISTINCT id) AS applications
FROM history WHERE length(firm(applicant))>=6 GROUP BY 1;

-- Count matches on any eligible positive action on the same award. The seller, DBA,
-- raw seller, parent and raw parent tests each respect field boundaries.
CREATE TABLE focus AS
WITH hits AS (
 SELECT DISTINCT mark,award FROM mentions WHERE src='prime'
   AND mark IN ('NEXSEAL','LEDVANCE','OCTRON','DJI','QUECTEL','SHINING 3D',
                'RAKWIRELESS','MINDRAY','MONOJECT','LEXMARK','DELL','MATRICE')
), labels AS (
 SELECT mark,p.award,p.seller,
        unnest([p.label,p.dba,p.raw_label,p.parent,p.raw_parent]) AS field
 FROM hits JOIN prime p USING(award)
 WHERE p.amount>0 AND nullif(trim(p.wording),'') IS NOT NULL
), holders AS (
 SELECT DISTINCT mark,k FROM parties JOIN cases USING(sn)
 SEMI JOIN hits USING(mark) WHERE role>='30' AND length(k)>=6
)
SELECT l.mark,l.award,l.seller,coalesce(bool_or(contains_word(field,l.mark)),false) AS brand,
       bool_or(h.k IS NOT NULL) AS holder
FROM labels l LEFT JOIN holders h ON h.mark=l.mark AND h.k=firm(l.field)
GROUP BY 1,2,3;

-- The two known transaction boundaries come from production-graph/periods.json.
-- A same-day action is deliberately not ordered relative to closing.
CREATE TABLE lexmark AS
SELECT m.award,m.row_id,m.day,
       CASE WHEN m.day BETWEEN b.opened+1 AND b.closed-1 THEN 'during'
            WHEN m.day>b.closed THEN 'after' ELSE 'boundary_or_before' END AS era
FROM mentions m CROSS JOIN ownership_window b WHERE m.src='prime' AND m.mark='LEXMARK';
