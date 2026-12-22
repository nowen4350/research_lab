-- Bounded research lists and hindsight ceilings. No future values in the listing rules.
WITH years AS (
    SELECT yr+offset_year AS yr, buyer,seller,item,sum(usd) AS purchases
    FROM flows CROSS JOIN range(3) r(offset_year)
    WHERE yr+offset_year BETWEEN 2010 AND 2023 GROUP BY ALL
), totals AS (
    SELECT yr,item,seller,sum(purchases) AS sales FROM years GROUP BY ALL
), baskets AS (
    SELECT yr,buyer,seller,left(item,4) AS heading,sum(purchases) AS value_usd
    FROM years GROUP BY ALL
), available AS (
    SELECT p.yr,p.buyer,p.item,t.seller,coalesce(y.purchases,0) AS local_sales,
           t.sales-local_sales AS other_sales,coalesce(b.value_usd,0)-local_sales AS related
    FROM plans p JOIN totals t USING(yr,item)
    LEFT JOIN years y USING(yr,buyer,item,seller)
    LEFT JOIN baskets b ON b.yr=p.yr AND b.buyer=p.buyer AND b.seller=t.seller
                        AND b.heading=left(p.item,4)
    WHERE t.seller NOT IN (p.buyer,p.leader) AND NOT list_contains(p.direct[:2],t.seller)
), policies AS (
    SELECT yr,buyer,item,
        first(seller ORDER BY local_sales DESC,seller) FILTER(local_sales>0) AS historical,
        first(seller ORDER BY other_sales DESC,seller) FILTER(other_sales>0) AS worldwide,
        first(seller ORDER BY related DESC,seller) FILTER(related>0 AND other_sales>0) AS sibling
    FROM available GROUP BY ALL
), ranked AS (
    SELECT p.yr,p.buyer,p.item,p.direct[:2] AS retained,p.leader,
           p.direct[3] AS current_third,historical,worldwide,coalesce(sibling,p.direct[3]) AS adjacent
    FROM plans p LEFT JOIN policies USING(yr,buyer,item)
), gains AS (
    SELECT r.yr,r.buyer,r.item,e.gains,r.current_third,r.historical,r.worldwide,r.adjacent,
        f.seller, list_contains(r.retained,f.seller) AS held, h.purchases>0 AS incumbent,
        greatest(0,f.usd-coalesce(prior.usd,0)) AS gained
    FROM ranked r JOIN events e USING(yr,buyer,item)
    LEFT JOIN flows f ON f.buyer=r.buyer AND f.item=r.item AND f.yr=r.yr+1 AND f.seller<>r.leader
    LEFT JOIN flows prior ON prior.buyer=r.buyer AND prior.item=r.item AND prior.yr=r.yr AND prior.seller=f.seller
    LEFT JOIN years h ON h.buyer=r.buyer AND h.item=r.item AND h.yr=r.yr AND h.seller=f.seller
), realized AS (
    SELECT yr,buyer,item,
        sum(if(held,gained,0))/greatest(1,gains) AS first_two,
        max(if(seller=current_third,gained,0))/greatest(1,gains) AS direct,
        max(if(seller=historical,gained,0))/greatest(1,gains) AS past,
        max(if(seller=worldwide,gained,0))/greatest(1,gains) AS abroad,
        max(if(seller=adjacent,gained,0))/greatest(1,gains) AS related,
        max(if(NOT held AND incumbent,gained,0))/greatest(1,gains) AS incumbent_max,
        max(if(NOT held,gained,0))/greatest(1,gains) AS any_max
    FROM gains GROUP BY yr,buyer,item,gains
), expanded AS (
    SELECT yr,buyer,item,left(item,4) AS heading,idx,benefit,
        first_two,incumbent_max,any_max
    FROM realized, unnest([direct,past,abroad,related]) WITH ORDINALITY AS t(benefit,idx)
), model AS (
    SELECT *, (coalesce(sum(benefit) OVER local_prior,0)+50*avg(benefit) OVER global_prior)/
               (count(*) OVER local_prior+50) AS estimate
    FROM expanded
    WINDOW local_prior AS (PARTITION BY idx,heading ORDER BY yr RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),
           global_prior AS (PARTITION BY idx ORDER BY yr RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
)
SELECT yr,buyer,item,first_two,incumbent_max,any_max,
       max(benefit) FILTER(idx=1) AS direct,max(benefit) FILTER(idx=2) AS past,
       max(benefit) FILTER(idx=3) AS abroad,max(benefit) FILTER(idx=4) AS related,
       first(benefit ORDER BY round(estimate,12) DESC,idx) AS learned,
       max(benefit) AS best, greatest(best,incumbent_max) AS extended
FROM model WHERE yr>=2015 GROUP BY yr,buyer,item,first_two,incumbent_max,any_max
