-- Recreate the exact FY2025 graph using the same subaward archive. Keep edges
-- keyed by reported identifiers separate from legal-name candidate links.
-- @network_edges
SELECT kind,count(*) AS links FROM edges GROUP BY 1 ORDER BY 1;

-- @network_coverage
WITH roster AS (SELECT DISTINCT id,trace.firm(label) AS k FROM names)
SELECT count(DISTINCT id) AS ids,
 count(DISTINCT id) FILTER(length(k)>=6) AS usable,
 count(DISTINCT id) FILTER(k IN (SELECT k FROM trace.us_titles)) AS us_title,
 count(DISTINCT id) FILTER(k IN (SELECT k FROM trace.links WHERE co='CN')) AS cn_party,
 (SELECT count(*) FROM subs) AS reports,
 (SELECT count(DISTINCT s.cik) FROM sec_ids s JOIN trace.links l
  ON s.id=l.lei WHERE l.co='CN') AS shared_ciks,
 (SELECT count(DISTINCT s.cik) FROM sec_ids s JOIN trace.chains c
  ON s.id=c.lei) AS indirect_ciks
FROM roster;

-- @network_bridge
SELECT count(DISTINCT c.id) AS registry_candidates,
 count(DISTINCT c.id) FILTER(g.parent_co='CN') AS group_hits,
 count(DISTINCT c.id) FILTER(g.parent_co='CN' AND g.child='5299005EDOORI5JCRN39') AS known_kuka,
 count(DISTINCT c.id) FILTER(g.child='5299005TQMYWOQHQP384'
    AND g.parent='5299005KY91C4C6U9H17') AS reaches_kion
FROM candidates c LEFT JOIN trace.groups g ON c.lei=g.child
WHERE c.source='uei' AND c.method='normalized';

-- @network_sellers
WITH subjects AS (
 SELECT DISTINCT id,trace.firm(label) AS k FROM names
 WHERE trace.firm(label) IN ('DEMATICCORP','ALIGNAEROSPACELLC','YAHAMOPTOELECTRONICSINC')
)
SELECT k,count(DISTINCT id) AS ids,count(DISTINCT p.buyer) AS buyers,
 coalesce(sum(p.reports),0)::BIGINT AS reports,
 count(DISTINCT s.id) FILTER (s.id IN (SELECT buyer FROM prime)) AS prime_ids
FROM subjects s LEFT JOIN pairs p ON s.id=p.supplier GROUP BY 1 ORDER BY 1;

-- @network_affiliates
-- A reviewed supplement. Membership comes from the four issuer cases,
-- never propagated from a similar name across other UEIs.
CREATE TEMP TABLE affiliates AS
WITH matches AS (
 SELECT trace.firm(label) AS k,supplier,country
 FROM subs WHERE trace.firm(label) IN ('PRESTOLITEELECTRICINC','DEMATICCORP',
      'PLANARSYSTEMSINC','AVMAXAIRCRAFTLEASINGINC')
)
SELECT k,min(supplier) AS id FROM matches GROUP BY k
HAVING count(DISTINCT supplier)=1 AND count(*)=count(supplier)
  AND bool_and(coalesce(country=if(k='AVMAXAIRCRAFTLEASINGINC','CAN','USA'),false));

SELECT a.k,count(*) AS reports,count(DISTINCT buyer) AS buyers,
 count(DISTINCT award) AS awards,countif(amount>0 AND fund='097') AS positives,
 countif(f.parent IS NULL) AS no_parent,
 countif(trace.firm(f.label) IN (SELECT k FROM trace.roles WHERE co='CN') OR
    coalesce(trace.firm(f.dba) IN (SELECT k FROM trace.roles WHERE co='CN'),false)) AS name_hit,
 countif(coalesce(trace.firm(f.parent) IN (SELECT k FROM trace.roles WHERE co='CN'),false)) AS parent_hit,
 countif(f.seller IN (SELECT supplier FROM country_flags WHERE any_cn)) AS overlap
FROM affiliates a JOIN trace.sub f ON a.id=f.seller
WHERE f.fy=2025 GROUP BY a.k ORDER BY 1;

-- @network_removal
SELECT 'country' AS scope,* FROM impact((SELECT list(supplier) FROM country_flags WHERE any_cn))
UNION ALL SELECT 'affiliates',* FROM impact((SELECT list(id) FROM affiliates))
UNION ALL SELECT 'both',* FROM impact((SELECT list(id) FROM (
 SELECT id FROM affiliates UNION SELECT supplier FROM country_flags WHERE any_cn
))) ORDER BY 1;
