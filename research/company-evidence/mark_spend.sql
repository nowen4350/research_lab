-- A prime award is eligible if all its positive actions identify one US federal
-- entity identifier. "US federal" describes the ID system, not recipient country.
CREATE TABLE stable AS
SELECT award,min(seller) AS seller FROM prime
WHERE amount>0 AND nullif(trim(award),'') IS NOT NULL
GROUP BY award HAVING count(DISTINCT seller)=1 AND bool_and(valid_id(seller));

CREATE VIEW eligible AS
SELECT 'prime' AS src,p.fy,p.day,p.award,p.seller,p.action_id AS row_id,p.wording
FROM prime p SEMI JOIN stable USING(award,seller)
WHERE amount>0 AND nullif(trim(wording),'') IS NOT NULL
UNION ALL
SELECT 'sub',fy,day,award,seller,report,wording FROM sub
WHERE amount>0 AND valid_id(seller) AND nullif(trim(award),'') IS NOT NULL
  AND nullif(trim(wording),'') IS NOT NULL;

-- Lookup all broad regional signs. Add exact spellings from each named graph
-- and group consolidation, the matched set, and fixed checks. Never split a long
-- sign into a shorter brand. All hits must match an entire normalized mark.
CREATE TABLE universe AS
SELECT co AS arm,k,sn FROM roles
UNION ALL
SELECT 'indirect',k,sn FROM chains
UNION ALL
SELECT 'control',k,sn FROM pairs WHERE arm='peer';

CREATE TABLE lexicon AS
WITH signs AS (
  SELECT mark FROM cases SEMI JOIN universe USING(sn)
  UNION SELECT mark FROM prior
  UNION SELECT unnest(['LEXMARK','DELL','NANOLN','THINKPAD','MONOJECT','BIO MOORE',
                       'SWISSLOG','ZXQTRNPLV','QXVPLNKRT'])
)
SELECT mark,split_part(mark,' ',1) AS w, split_part(mark,' ',2) AS second_word,
       split_part(mark,' ',3) AS third_word
FROM signs WHERE searchable(mark);

CREATE TABLE texts AS SELECT row_number() OVER () AS tid,txt FROM (
  SELECT DISTINCT words(wording) AS txt FROM (SELECT DISTINCT wording FROM eligible)
) WHERE txt IS NOT NULL;

CREATE TABLE word_index AS
WITH split AS (SELECT tid,string_split(txt,' ') AS arr FROM texts)
SELECT tid,token AS w,arr[i+1] AS next1,arr[i+2] AS next2
FROM split,unnest(arr) WITH ORDINALITY AS r(token,i)
SEMI JOIN (SELECT DISTINCT w FROM lexicon) d ON d.w=token;

CREATE TABLE phrases AS
SELECT DISTINCT tid,mark FROM word_index JOIN lexicon USING(w)
WHERE (second_word='' OR second_word=next1) AND (third_word='' OR third_word=next2);
DROP TABLE word_index;

CREATE TABLE mentions AS
WITH identified AS (
 SELECT t.tid,e.* EXCLUDE(wording)
 FROM eligible e JOIN (SELECT * FROM texts SEMI JOIN phrases USING(tid)) t
   ON t.txt=words(e.wording)
)
SELECT i.*,h.mark FROM identified i JOIN phrases h USING(tid);
DROP TABLE phrases;

-- The screen covers registration intervals. Role dates and purchase evidence
-- still require separate checks. Collapse repeated serials before counting awards.
CREATE TABLE roster AS
SELECT u.arm,u.k,c.sn,c.mark,c.registered,c.canceled
FROM universe u JOIN cases c USING(sn)
WHERE c.registered IS NOT NULL AND searchable(c.mark);

CREATE TABLE named AS
SELECT DISTINCT r.arm,r.k,m.src,m.award,m.seller,m.mark
FROM mentions m JOIN roster r USING(mark)
WHERE in_period(m.day,r.registered,r.canceled);

-- Co-mentions require two distinct non-nested marks on the same description,
-- with the same unambiguous registry candidate and the same original registrant key.
CREATE TABLE doubles AS
WITH candidates AS (
 SELECT DISTINCT m.row_id,m.award,m.tid,m.mark,m.day,r.k,d.lei
 FROM mentions m JOIN roster r USING(mark) JOIN roles a ON a.sn=r.sn AND a.k=r.k
 JOIN directory d ON d.k=r.k AND d.co=r.arm
 WHERE r.arm='CN' AND a.co='CN' AND a.registrant AND d.lei IS NOT NULL
   AND m.src='prime' AND in_period(m.day,r.registered,r.canceled)
)
SELECT a.award,a.day,a.row_id,a.tid,a.k,a.lei,a.mark AS first_mark,b.mark AS second_mark
FROM candidates a JOIN candidates b USING(row_id,award,tid,k,lei)
WHERE a.mark<b.mark AND NOT contains_word(a.mark,b.mark) AND NOT contains_word(b.mark,a.mark);

-- Date filter applies to the GLEIF relationship period, not filing or accounting dates.
CREATE TABLE indirect AS
SELECT DISTINCT m.src,m.row_id,m.award,m.day,m.mark,m.seller,m.tid,
       x.lei,x.parent,x.co,x.k
FROM mentions m JOIN cases c USING(mark) JOIN chains x USING(sn)
WHERE in_period(m.day,c.registered,c.canceled) AND in_period(m.day,x.since,x.until_date);

-- Review one small complete retrospective stratum, not just interesting examples.
CREATE TABLE shortlist AS
SELECT DISTINCT mark,award FROM indirect
WHERE src='prime' AND length(mark)>=6
QUALIFY count(DISTINCT award) OVER (PARTITION BY mark)<=10;
