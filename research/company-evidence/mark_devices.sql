-- FDA facility records and the two directions of the same registration link.
CREATE TABLE facilities AS
SELECT reg_key,iso_country_code AS co,state_id AS state,firm(name) AS k,
       initial_importer_flag AS flag
FROM dev.establishments WHERE address_type_id='F' AND reg_status_id='1';

CREATE TABLE imports AS
SELECT DISTINCT m.reg_key AS importer,m.manufacturer_reg_key AS maker,m.key_val AS lid,
       r.establishment_type_id AS role,l.premarket_submission_number AS pre,
       i.state,i.k AS ik,j.k AS mk,j.co
FROM dev.manufacturers m JOIN dev.importers f ON f.key_val=m.key_val
 AND f.importer_reg_key=m.reg_key AND f.establishment_reg_key=m.manufacturer_reg_key
JOIN facilities i ON i.reg_key=m.reg_key AND i.co='US' AND i.flag='Y'
JOIN facilities j ON j.reg_key=m.manufacturer_reg_key
JOIN dev.listings l ON l.reg_key=j.reg_key AND l.key_val=m.key_val
JOIN dev.listing_roles r ON r.registration_listing_id=l.registration_listing_id AND r.reg_key=j.reg_key
WHERE r.establishment_type_id IN ('1','5');

CREATE TABLE provider AS
WITH local AS (
 SELECT k,min(state) AS state,min(seller) AS seller FROM vendors
 WHERE country IN ('US','USA') GROUP BY k
 HAVING count(DISTINCT state)=1 AND count(DISTINCT seller)=1
)
SELECT i.*,l.seller FROM imports i JOIN local l ON i.ik=l.k AND i.state=l.state
WHERE i.co='CN';

-- Do not transfer the legal identity of an importer to other labelers using
-- the same 510(k). A common premarket submission alone doesn't identify a lot.
CREATE TABLE labeled AS
SELECT DISTINCT i.*,d.primaryDI AS di,d.brandName AS brand,
       d.catalogNumber AS catalog,d.versionModelNumber AS model,d.devicePublishDate AS pub
FROM provider i JOIN di.submissions x ON i.pre=x.submissionNumber
JOIN di.devices d USING(primaryDI)
WHERE firm(d.companyName)=i.ik AND d.deviceCommDistributionStatus='In Commercial Distribution';

CREATE TABLE factory AS
SELECT DISTINCT p.*,r.sn FROM labeled p JOIN roles r ON p.mk=r.k AND r.co=p.co
JOIN cases c ON c.sn=r.sn
WHERE (r.registrant OR r.later) AND c.registered IS NOT NULL AND c.canceled IS NULL;

-- Exact, intact model or catalog tokens anywhere, not just under the brand or importer.
CREATE TABLE models AS
SELECT DISTINCT pre,di,unnest([words(catalog),words(model)]) AS code FROM factory;

CREATE TABLE device_hits AS
WITH tokens AS (
 SELECT tid,unnest(string_split(txt,' ')) AS code FROM texts
)
SELECT DISTINCT m.*,t.tid FROM tokens t JOIN models m USING(code)
WHERE length(code)>=4 AND regexp_matches(code,'[0-9]');
