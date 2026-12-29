-- Exploratory only. Key functions deliberately keep suffixes. ASCII loss is measured.
CREATE MACRO firm(x) AS nullif(regexp_replace(upper(x),'[^A-Z0-9]','','g'),'');
CREATE MACRO words(x) AS nullif(trim(regexp_replace(upper(x),'[^A-Z0-9]+',' ','g')),'');
CREATE MACRO corp(x) AS x IN ('03','09','10','11','16','99');
CREATE MACRO asia(x) AS x IN ('CN','HK','MO','TW');
CREATE MACRO searchable(x) AS length(x) BETWEEN 3 AND 48
    AND regexp_matches(x,'[A-Z]') AND len(string_split(x,' '))<=3;
CREATE MACRO valid_id(x) AS coalesce(regexp_full_match(x,'[A-Z0-9]{12}'),false);
CREATE MACRO contains_word(x,m) AS contains(' '||words(x)||' ',' '||m||' ');
CREATE MACRO in_period(d,b,e) AS d>b AND (e IS NULL OR d<e);

CREATE TABLE cases AS
SELECT serial_no AS sn,words(mark_id_char) AS mark,filing_dt AS filed,
       registration_dt AS registered,cancel_dt AS canceled,abandon_dt AS abandoned
FROM tm.case_file;

CREATE TABLE parties AS
SELECT serial_no AS sn,own_type_cd AS role, own_entity_cd AS typ,
       own_nalty_country_cd AS co,own_addr_country_cd AS addr,own_nalty_state_cd AS state,
       firm(own_name) AS k
FROM tm.owner WHERE corp(own_entity_cd) AND firm(own_name) IS NOT NULL;

-- Retain all roles in parties. 'later' is an owner field, never an equity or transfer date.
CREATE TABLE roles AS
SELECT co,k,sn,bool_or(role='10') AS original,bool_or(role='30') AS registrant,
       bool_or(role>'30') AS later
FROM parties WHERE co=addr AND asia(co) GROUP BY co,k,sn;

-- A single same-country active LEI across all three projected spellings. No fallback
-- on a different jurisdiction. An ACTIVE entity can have a lapsed registration.
CREATE TABLE directory AS
WITH keys AS (
  SELECT lei,split_part(jurisdiction,'-',1) AS co,
         unnest([firm(legal_name),firm(other_name),firm(transliteration)]) AS k
  FROM reg.lei2 WHERE entity_status='ACTIVE'
)
SELECT co,k,count(DISTINCT lei) AS choices,
       CASE WHEN count(DISTINCT lei)=1 THEN min(lei) END AS lei
FROM keys WHERE length(k)>=6 GROUP BY co,k;

CREATE TABLE parents AS
SELECT DISTINCT r.start_id AS child,r.end_id AS parent,r.relationship_type AS kind,
       p.since,p.until_date,split_part(a.jurisdiction,'-',1) AS child_co,
       split_part(b.jurisdiction,'-',1) AS parent_co
FROM reg.rr r JOIN periods p ON (p.child_id,p.parent_id,p.kind,p.status_code,p.published)=
        (r.start_id,r.end_id,r.relationship_type,r.relationship_status,r.registration_status)
JOIN reg.lei2 a ON a.lei=r.start_id JOIN reg.lei2 b ON b.lei=r.end_id
WHERE r.start_type='LEI' AND r.end_type='LEI' AND r.start_id<>r.end_id
  AND r.relationship_status='ACTIVE' AND r.registration_status='PUBLISHED'
  AND r.relationship_type IN ('IS_ULTIMATELY_CONSOLIDATED_BY','IS_DIRECTLY_CONSOLIDATED_BY');

-- One documented ultimate only. An address is not a jurisdiction.
CREATE TABLE groups AS
SELECT child,parent,child_co,parent_co,since,until_date FROM parents
WHERE kind='IS_ULTIMATELY_CONSOLIDATED_BY'
QUALIFY count(*) OVER (PARTITION BY child)=1;

-- The holder may have changed before or after a given order. Keep title review separate.
CREATE TABLE chains AS
SELECT DISTINCT x.co,x.k,x.sn,x.role,d.lei,g.parent,g.since,g.until_date
FROM parties x JOIN directory d USING(co,k)
JOIN groups g ON d.lei=g.child
WHERE g.parent_co='CN' AND x.co<>'CN' AND x.addr=x.co AND x.role>='30';

CREATE TABLE dates AS
SELECT serial_no AS sn, event_dt AS updated FROM events WHERE event_cd='ASGN';

CREATE TABLE names AS
SELECT 'prime' AS src,label,dba,parent,seller,parent_id,country,state,min(day) AS lo,
       max(day) AS hi,count(*) AS n FROM prime GROUP BY ALL
UNION ALL
SELECT 'sub',label,dba,parent,seller,parent_id,country,state,min(day),max(day),count(*)
FROM sub GROUP BY ALL;

CREATE TABLE vendors AS
SELECT src,firm(label) AS k,firm(parent) AS pk,firm(dba) AS dk,seller,state,country,
       min(lo) AS lo,max(hi) AS hi,sum(n)::BIGINT AS n
FROM names WHERE valid_id(seller) GROUP BY ALL;

-- Search the complete name roster, including negative actions and old reports.
CREATE TABLE handovers AS
SELECT DISTINCT h.co,h.k,h.sn,u.k AS us_key,v.src,v.seller,u.state AS incorporated,
       v.state AS recipient_state
FROM roles h JOIN parties u USING(sn) JOIN vendors v ON v.k=u.k
WHERE h.later AND u.role='30' AND u.co='US' AND u.addr='US' AND h.k<>u.k
    AND length(u.k)>=6 AND v.country IN ('US','USA');

CREATE TABLE prior AS
SELECT DISTINCT source,kind,firm(label) AS k,words(label) AS mark FROM old_nodes
WHERE firm(label) IS NOT NULL;
