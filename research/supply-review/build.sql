-- Positive actions within one award, pair and fiscal year. Keep conflicts unknown.
CREATE OR REPLACE MACRO valid_uei(u) AS
  (regexp_full_match(u, '[A-Z0-9]{12}') AND u <> '000000000000');
CREATE OR REPLACE MACRO in_scope(p,n) AS
  (regexp_full_match(p,'[0-9]{4}') AND regexp_full_match(n,'3[1-3][0-9]{4}'));
CREATE OR REPLACE MACRO agreed(x) AS
  (CASE WHEN count(x)=count(*) AND min(x)=max(x) THEN min(x) END);
CREATE OR REPLACE MACRO positive_count(n) AS
  (CASE WHEN regexp_full_match(n,'[+]?[0-9]+([.]0+)?') AND try_cast(n AS BIGINT)>0
   THEN try_cast(n AS BIGINT) END);

CREATE OR REPLACE TEMP TABLE grouped_awards AS
SELECT psc,industry,award,count(*) AS actions,agreed(uei) AS uei,
       agreed(CASE WHEN valid_uei(owner) THEN owner END) AS owner,
       agreed(size_class) AS size_class,
       agreed(CASE WHEN vehicle IS NOT NULL AND vehicle_agency IS NOT NULL
             THEN vehicle_agency || ':' || vehicle END) AS arrangement,
       min(signed_day) AS first_day, max(signed_day) AS last_day,
       agreed(origin) AS origin
FROM current_actions
WHERE obligation>0 AND award IS NOT NULL AND in_scope(psc,industry)
GROUP BY psc,industry,award;
CREATE OR REPLACE TEMP VIEW awards AS
SELECT *,coalesce(owner,uei) AS family FROM grouped_awards WHERE valid_uei(uei);

-- Separate standalone base actions. Do all de-duplication before restricting to manufacturing.
CREATE OR REPLACE TEMP VIEW base AS
SELECT office, solicitation, signed_day, psc, industry, award, uei, positive_count(offers) AS n
FROM current_actions WHERE obligation>0 AND modification='0'
  AND vehicle IS NULL AND form IN ('B','D');
CREATE OR REPLACE TEMP TABLE requests AS
WITH checked AS (
 SELECT *,count(DISTINCT uei) OVER (PARTITION BY award) AS winners,
        count(DISTINCT (office,solicitation)) OVER (PARTITION BY award) AS solicitations
 FROM base
)
SELECT office,solicitation, min(signed_day) AS first_day,
       agreed(psc) AS psc, agreed(industry) AS industry, agreed(n) AS offers,
       bool_and(coalesce(valid_uei(uei),false) AND award IS NOT NULL
                AND winners=1 AND solicitations=1) AS valid,
       count(*) AS entries,count(DISTINCT award) AS keys
FROM checked WHERE nullif(office,'') IS NOT NULL AND nullif(solicitation,'') IS NOT NULL
GROUP BY office,solicitation;
CREATE OR REPLACE TEMP VIEW standalone AS
SELECT * FROM requests WHERE valid AND in_scope(psc,industry);

-- Preserve both line and history before any joins to trade or other firms.
CREATE OR REPLACE TEMP VIEW history AS
WITH totals AS (
 SELECT psc,industry,count(*) AS awards, count(DISTINCT uei) AS recipients,
        count(DISTINCT family) AS families, count(arrangement) AS attached,
        count(DISTINCT arrangement)+countif(arrangement IS NULL) AS arrangements,
        countif(owner IS NULL) AS no_parent, countif(size_class='S') AS small
 FROM awards GROUP BY psc,industry
), leaders AS (
 SELECT psc, industry, max(n) AS largest FROM
   (SELECT psc,industry,family,count(*) AS n FROM awards GROUP BY psc,industry,family)
 GROUP BY psc,industry
), bids AS (
 SELECT psc,industry,count(offers) AS known,countif(offers=1) AS one_bid
 FROM standalone GROUP BY psc,industry
)
SELECT totals.*, largest, coalesce(known,0) AS known,coalesce(one_bid,0) AS one_bid
FROM totals JOIN leaders USING(psc,industry) LEFT JOIN bids USING(psc,industry);
