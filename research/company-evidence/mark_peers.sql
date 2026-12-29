-- All eligible jurisdictions enter the collision denominator. Restrict the match
-- separately. Each filing contributes its first listed class at most once.
CREATE TABLE baseline AS
WITH applicants AS (
    SELECT sn,min(k) AS k,min(co) AS co,bool_or(typ='99') AS other
    FROM parties WHERE role='10' AND co=addr GROUP BY sn HAVING count(DISTINCT (co,k))=1
), codes AS (
    SELECT serial_no AS sn,min(primary_cd) AS cls FROM tm.classification
    WHERE class_seq=1 GROUP BY 1 HAVING count(DISTINCT primary_cd)=1
)
SELECT a.*,c.mark,c.filed,cls
FROM applicants a JOIN cases c USING(sn) JOIN codes USING(sn)
WHERE year(filed) BETWEEN 2010 AND 2023 AND registered<=DATE '2024-09-30'
  AND (canceled IS NULL OR canceled>DATE '2024-09-30') AND searchable(mark) AND length(k)>=6;

-- Apply the same street + postal layout test as correspondence.sql. Do not export
-- these hashes: there are low-entropy inputs. Neither key identifies a person.
CREATE TABLE signals AS
WITH locations AS (
    SELECT serial_no AS sn,
           sha256(regexp_replace(upper(trim(cor_addr_2)),'\s+',' ','g')||'|'||
                  regexp_extract(trim(cor_addr_3),'([0-9]{5})(-[0-9]{4})?$',1)) AS office
    FROM raw_correspondent
    WHERE upper(trim(cor_addr_4))='UNITED STATES' AND nullif(trim(cor_addr_5),'') IS NULL
      AND regexp_matches(trim(cor_addr_2),'^[0-9]+\s+')
      AND regexp_matches(trim(cor_addr_3),' [0-9]{5}(-[0-9]{4})?$')
    QUALIFY count(*) OVER (PARTITION BY serial_no)=1
)
SELECT b.*,sha256(nullif(upper(trim(f.attorney_name)),'')) AS counsel,
       CASE WHEN nullif(trim(f.attorney_name),'') IS NOT NULL THEN l.office END AS office
FROM baseline b JOIN raw_case_file f ON b.sn=f.serial_no LEFT JOIN locations l USING(sn);

-- One filing per applicant key. Exactly balanced strata, without replacement.
-- A digest orders the rows deterministically, it is not a prediction.
CREATE TABLE anchors AS
WITH ranked AS (
    SELECT *,count(*) OVER (PARTITION BY co,k) AS size,
       row_number() OVER (PARTITION BY co,k ORDER BY sha256('mark-v1/'||sn),sn) AS pos
    FROM baseline WHERE co IN ('CN','JP','KR','DE','GB','FR','CA','AU','NL','CH','IT')
)
SELECT sn,co,k,mark,if(co='CN','CN','peer') AS arm,
       (year(filed),cls,other,len(string_split(mark,' ')),regexp_matches(mark,'[0-9]'),
        CASE WHEN length(mark)<=4 THEN 1 WHEN length(mark)<=7 THEN 2
             WHEN length(mark)<=11 THEN 3 ELSE 4 END,
        CASE WHEN size=1 THEN 1 WHEN size<=5 THEN 2 ELSE 3 END) AS stratum
FROM ranked WHERE pos=1;

CREATE TABLE pairs AS
WITH numbered AS (
    SELECT *,row_number() OVER (PARTITION BY arm,stratum ORDER BY sha256('peer-v1/'||sn),sn) AS idx
    FROM anchors
)
SELECT n.stratum,n.idx,n.arm,n.co,n.k,n.sn,n.mark
FROM numbered n SEMI JOIN numbered o ON n.stratum=o.stratum AND n.idx=o.idx AND n.arm<>o.arm;

-- Denominator for frequency of potentially misleading clues.
CREATE TABLE all_clues AS
SELECT co,k,sn,unnest(['counsel','office','mark']) AS kind,unnest([counsel,office,mark]) AS clue
FROM signals;
CREATE TABLE breadth AS
SELECT kind,clue,count(DISTINCT (co,k)) AS applicants FROM all_clues
WHERE clue IS NOT NULL GROUP BY 1,2;

-- Independent GLEIF cross-check among applicants on BOTH sides with a unique
-- ultimate group. Count each distinct US / non-US LEI pair once per clue.
CREATE TABLE mapped AS
SELECT DISTINCT s.co,d.lei,g.parent,s.kind,s.clue
FROM all_clues s JOIN directory d USING(co,k) JOIN groups g ON d.lei=g.child
WHERE s.clue IS NOT NULL
UNION
SELECT DISTINCT b.co,d.lei,g.parent,'prefix',left(b.k,6)
FROM baseline b JOIN directory d USING(co,k) JOIN groups g ON d.lei=g.child;

CREATE TABLE cross_pairs AS
SELECT DISTINCT l.co,l.lei AS overseas,r.lei AS domestic,l.kind,
       l.parent=r.parent AS same_group
FROM mapped l JOIN mapped r ON l.kind=r.kind AND l.clue=r.clue
WHERE l.co<>'US' AND r.co='US';
