-- Selected profiles, including disagreements. Never infer component origin from a parent.
WITH selected AS (
  SELECT *, CASE
    WHEN label='DILL AIR CONTROLS PRODUCTS LLC' THEN 'valves'
    WHEN label='LENOVO (UNITED STATES) INC.' THEN 'servers'
    WHEN parent_name='SIEMENS HEALTHINEERS LTD.' THEN 'country_control'
    WHEN parent_name='ARAMARK SERVICE INDUSTRIES (CHINA) CO.  LTD.' THEN 'raw_control'
  END AS example
  FROM actions
)
SELECT example,count(*) AS actions,count(DISTINCT award) AS awards,
       count(DISTINCT buyer) AS buyers,count(DISTINCT parent_key) AS parent_ids,
       countif(buyer=parent_key) AS self_parent,
       countif(parent_name='SHANGHAI BAOLONG AUTOMOTIVE CORPORATION') AS baolong_parent,
       countif(parent_raw=label) AS raw_self,countif(parent_name<>parent_raw) AS changed_name,
       countif(ownership='U.S. OWNED BUSINESS') AS us_ownership,
       countif(country='USA') AS us_recipient,countif(country='KOR') AS kr_recipient,
       countif(origin='USA') AS us_origin,countif(origin IN ('CN','CHN')) AS cn_origin,
       countif(fund='097') AS defense_funded,
       countif(amount>0) AS positive,countif(amount<0) AS negative,countif(amount=0) AS zero,
       count(DISTINCT award) FILTER (amount>0) AS positive_awards,
       sum((amount*100)::BIGINT) AS net_cents
FROM selected WHERE example IS NOT NULL GROUP BY 1 ORDER BY 1;
