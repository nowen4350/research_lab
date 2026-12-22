-- One orientation per partner. All joins use only the current year.
WITH markets AS (
    SELECT yr, buyer, item, sum(usd) AS amount, max(usd) AS largest,
           first(seller ORDER BY usd DESC, seller) AS leader
    FROM flows GROUP BY ALL
    HAVING sum(usd)>=10000000 AND 10*max(usd)>=3*sum(usd)
), world AS (
    SELECT yr,item,seller,sum(usd) AS sales FROM flows GROUP BY ALL
), basket AS (
    SELECT yr,buyer,seller,left(item,4) AS heading,sum(usd) AS related
    FROM flows GROUP BY ALL
), possible AS (
    SELECT m.*,w.seller,coalesce(f.usd,0) AS here,w.sales-coalesce(f.usd,0) AS elsewhere,
           coalesce(b.related,0)-coalesce(f.usd,0) AS siblings
    FROM markets m JOIN world w USING(yr,item)
    LEFT JOIN flows f USING(yr,buyer,item,seller)
    LEFT JOIN basket b ON b.yr=m.yr AND b.buyer=m.buyer AND b.seller=w.seller
                       AND b.heading=left(m.item,4)
    WHERE w.seller NOT IN (m.buyer,m.leader)
), ranked AS (
    SELECT *,row_number() OVER (PARTITION BY yr,buyer,item ORDER BY here DESC,seller) AS rn
    FROM possible
), shortlists AS (
    SELECT yr,buyer,item,
           list(seller ORDER BY here DESC,seller) FILTER (here>0 AND rn<=3) AS current_links,
           list(seller ORDER BY elsewhere DESC,seller) FILTER (elsewhere>0)[:3] AS worldwide,
           first(seller ORDER BY siblings DESC,seller)
               FILTER (siblings>0 AND elsewhere>0 AND (rn>2 OR here=0)) AS alternate
    FROM ranked GROUP BY ALL
)
SELECT yr,buyer,item,leader,amount,largest,coalesce(current_links,[]) AS direct,
       coalesce(worldwide,[]) AS global_links,
       CASE WHEN alternate IS NULL THEN coalesce(current_links,[])
            ELSE list_append(coalesce(current_links,[])[:2],alternate) END AS adjacent
FROM markets LEFT JOIN shortlists USING(yr,buyer,item)
ORDER BY yr,buyer,item
