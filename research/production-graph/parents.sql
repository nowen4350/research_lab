-- Compute uniqueness before looking for a foreign relationship.
CREATE TEMP TABLE candidates AS
WITH profiles AS (
    SELECT DISTINCT candidate, seller, state
    FROM subs
    WHERE area='US' AND fy=2025 AND seller IS NOT NULL AND length(candidate)>=6
), eligible AS (
    SELECT * FROM profiles
    QUALIFY count(DISTINCT seller) OVER (PARTITION BY candidate)=1
), registry AS (
    SELECT LEI, firm_key(legal_name) AS candidate, jurisdiction
    FROM gleif.lei2 WHERE entity_status='ACTIVE' AND legal_country='US'
), single_lei AS (
    SELECT * FROM registry QUALIFY count(*) OVER (PARTITION BY candidate)=1
)
SELECT DISTINCT seller,lei,candidate FROM eligible JOIN single_lei USING (candidate)
WHERE jurisdiction='US-'||state;

CREATE TEMP TABLE relationships AS
SELECT DISTINCT c.*, r.relationship_type AS kind, par.jurisdiction, par.lei AS parent_id
FROM candidates c JOIN gleif.rr r ON c.lei=r.start_id
JOIN gleif.lei2 par ON par.lei=r.end_id
WHERE r.start_type='LEI' AND r.end_type='LEI' AND start_id<>end_id
  AND r.relationship_status='ACTIVE' AND r.registration_status='PUBLISHED'
  AND r.relationship_type IN ('IS_DIRECTLY_CONSOLIDATED_BY','IS_ULTIMATELY_CONSOLIDATED_BY');
