SELECT count(*) AS filers, countif(entityType='operating') AS operating,
       count(r.lei) AS linked, countif(entityType='operating' AND r.lei IS NOT NULL) AS linked_operating
FROM base.filers f LEFT JOIN registry.lei2 r ON f.lei=r.lei
