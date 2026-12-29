-- The comparison uses the very same positive, identified actions with descriptions.
-- Keep aliases separate so a phrase cannot straddle fields.
CREATE TABLE labels AS
WITH identity_fields AS (
 SELECT DISTINCT label,raw_label,dba,parent,raw_parent FROM prime
 SEMI JOIN stable USING(award,seller)
 WHERE amount>0 AND nullif(trim(wording),'') IS NOT NULL
), separate AS (
 SELECT unnest(['recipient','recipient','recipient','parent','parent']) AS scope,
        unnest([label,raw_label,dba,parent,raw_parent]) AS field FROM identity_fields
)
SELECT DISTINCT scope,firm(field) AS k,words(field) AS txt
FROM separate WHERE words(field) IS NOT NULL;

CREATE TABLE simple AS
WITH split AS (SELECT scope,string_split(txt,' ') AS arr FROM labels)
SELECT DISTINCT scope,mark FROM split,unnest(arr) WITH ORDINALITY AS r(token,i)
JOIN lexicon ON token=w
WHERE (second_word='' OR second_word=arr[i+1]) AND (third_word='' OR third_word=arr[i+2]);

-- Look for each anchor's own registration interval, not those of similar signs.
CREATE TABLE paired_flags AS
WITH located AS (
 SELECT DISTINCT p.sn FROM pairs p JOIN cases c USING(sn)
 JOIN mentions m ON p.mark=m.mark
 WHERE m.src='prime' AND in_period(m.day,c.registered,c.canceled)
), clues AS (
 SELECT sn,max(applicants) FILTER (kind='counsel') AS lawyers,
        max(applicants) FILTER (kind='office') AS offices,
        max(applicants) FILTER (kind='mark') AS spellings
 FROM all_clues JOIN breadth USING(kind,clue) SEMI JOIN pairs USING(sn) GROUP BY 1
)
SELECT p.*,b.lawyers,b.offices,b.spellings,l.sn IS NOT NULL AS description,
       s.mark IS NOT NULL AS label_sign,f.k IS NOT NULL AS legal_key
FROM pairs p LEFT JOIN located l USING(sn) JOIN clues b USING(sn)
LEFT JOIN (SELECT DISTINCT mark FROM simple) s USING(mark)
LEFT JOIN (SELECT DISTINCT k FROM labels) f USING(k);

-- A second route independent of GLEIF. Demand one worldwide corporate key in
-- registrant and later roles across all dates, plus a literal substring in its name.
CREATE TABLE sole AS
WITH marks AS (
 SELECT DISTINCT mark FROM named
 WHERE arm='CN' AND src='prime' AND length(firm(mark))>=5
), unique_name AS (
 SELECT mark,min(co) AS co,min(k) AS k FROM cases JOIN parties USING(sn)
 SEMI JOIN marks USING(mark)
 WHERE role>='30' GROUP BY mark HAVING count(DISTINCT (co,k))=1
)
SELECT DISTINCT h.mark,r.k,h.award,h.row_id,h.day,h.tid,c.sn
FROM unique_name n JOIN roles r USING(k,co) JOIN cases c USING(sn,mark)
JOIN mentions h USING(mark)
WHERE h.src='prime' AND n.co='CN' AND (r.registrant OR r.later)
 AND in_period(h.day,c.registered,c.canceled);

CREATE TABLE distinctive AS
SELECT * FROM sole WHERE contains(k,firm(mark));
