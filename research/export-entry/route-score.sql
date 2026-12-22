WITH changes AS (
    SELECT p.yr,p.buyer,p.item,p.amount,p.largest,p.leader,f.seller,
           f.usd, coalesce(prior.usd,0) AS previous,
           CASE WHEN f.seller<>p.leader THEN greatest(0,f.usd-coalesce(prior.usd,0)) ELSE 0 END AS gain,
           list_contains(p.direct,f.seller) AS direct,
           list_contains(p.global_links,f.seller) AS global_links,
           list_contains(p.adjacent,f.seller) AS adjacent
    FROM plans p LEFT JOIN flows f
      ON f.yr=p.yr+1 AND f.buyer=p.buyer AND f.item=p.item
    LEFT JOIN flows prior
      ON prior.yr=p.yr AND prior.buyer=p.buyer AND prior.item=p.item AND prior.seller=f.seller
)
SELECT yr,buyer,item,amount,sum(usd) AS later,
       coalesce(max(usd) FILTER (seller=leader),0) AS remaining,
       largest-remaining AS lost,2*remaining<=largest AS dropped,
       sum(gain) AS gains,sum(if(previous>0,gain,0)) AS established,
       sum(if(direct,gain,0)) AS direct_sum,max(if(direct,gain,0)) AS direct_max,
       sum(if(global_links,gain,0)) AS world_sum,max(if(global_links,gain,0)) AS world_max,
       sum(if(adjacent,gain,0)) AS adjacent_sum,max(if(adjacent,gain,0)) AS adjacent_max
FROM changes
GROUP BY yr,buyer,item,amount,largest
