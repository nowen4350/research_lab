-- A route is a hypothesis. Only the first edge has a measured import share.
WITH RECURSIVE
uses(src, relation, dst, source_id) AS (VALUES
  ('Helium', 'process input', 'semiconductor manufacturing', 'USGS-He p1'),
  ('semiconductor manufacturing', 'produces', 'semiconductors', 'USITC p166'),
  ('semiconductors', 'component', 'motor vehicles', 'USITC p166'),
  ('Rare-earth compounds and metals', 'global use', 'permanent magnets', 'USGS-RE p1'),
  ('permanent magnets', 'component', 'internal permanent magnet motors', 'DOE motors'),
  ('internal permanent magnet motors', 'possible drivetrain', 'motor vehicles', 'DOE motors')
),
paths(country, material, import_pct, period, node, nodes, relations, evidence) AS (
  SELECT country, detail, cast(raw AS DOUBLE), period, detail,
         [detail], ['US import source'], ['USGS MCS 2026']
  FROM base.minerals
  WHERE section='Import Sources' AND unit='percent' AND period='2021–24'
    AND ((detail='Helium' AND country IN ('Qatar','China'))
      OR (detail='Rare-earth compounds and metals' AND country='China'))
  UNION ALL
  SELECT p.country,p.material,p.import_pct,p.period,u.dst,
         list_append(nodes,u.dst),list_append(relations,u.relation),
         list_append(evidence,u.source_id)
  FROM paths p JOIN uses u ON p.node=u.src
  WHERE NOT list_contains(nodes,u.dst) AND len(nodes)<6
)
SELECT country,material,period,import_pct,nodes,relations,evidence
FROM paths WHERE node='motor vehicles'
ORDER BY material,country
