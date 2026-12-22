-- A descriptive comparison. Every peer gets the same calendar window as the subject.
-- Use only first-tier filings with both IDs. Exclude the reviewed UEI from the denominator.
WITH targets AS (
  SELECT firm,min(seller) AS target, count(*) n,count(DISTINCT fy) AS nfys,
         count(DISTINCT buyer) AS breadth,
         bool_or(coalesce(it_terms,false)) AS computing
  FROM inside_period WHERE buyer IS NOT NULL GROUP BY firm HAVING count(DISTINCT seller)=1
), candidates_by_buyer AS (
  SELECT d.firm, s.seller,s.buyer, count(*) AS nr,count(DISTINCT s.fy) AS ny,
         bool_or(coalesce(s.it_terms,false)) AS computing
  FROM deals d JOIN subs s ON s.reported>d.opening AND s.reported<d.closing
  WHERE s.area='US' AND s.buyer IS NOT NULL AND s.seller IS NOT NULL
  GROUP BY d.firm,s.seller,s.buyer
), population AS (
  SELECT firm,seller,sum(nr) AS reports,count(*) AS buyers,
         countif(ny>1) AS repeated,bool_or(computing) AS computing
  FROM candidates_by_buyer GROUP BY firm,seller
), active AS (
  SELECT d.firm,s.seller,count(DISTINCT s.fy) AS ny
  FROM deals d JOIN subs s ON s.reported>d.opening AND s.reported<d.closing
  WHERE s.area='US' AND s.buyer IS NOT NULL AND s.seller IS NOT NULL
  GROUP BY d.firm,s.seller
), comparisons AS (
  SELECT p.firm,p.buyers>=t.breadth AS at_least,
         p.repeated>=b.repeated AS repeat_at_least,
         p.reports*5>=t.n*4 AND p.reports*4<=t.n*5 AND a.ny=t.nfys AS peer_match,
         t.computing AND p.computing AS both_computing
  FROM population p JOIN active a USING(firm,seller)
  JOIN targets t USING(firm) JOIN population b ON b.firm=t.firm AND b.seller=t.target
  WHERE p.seller<>t.target
)
SELECT firm,count(*) AS others,countif(at_least) AS as_broad,
       countif(peer_match) AS similar_reports,
       countif(peer_match AND at_least) AS similar_as_broad,
       countif(peer_match AND repeat_at_least) AS similar_as_persistent,
       countif(peer_match AND both_computing) AS computing_subset,
       countif(peer_match AND both_computing AND at_least) AS computing_as_broad
FROM comparisons GROUP BY firm ORDER BY firm;
