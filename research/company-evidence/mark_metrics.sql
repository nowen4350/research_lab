-- @source
SELECT (SELECT count(*) FROM tm.owner) AS owner_rows,
       (SELECT count(*) FROM parties) AS keyed_rows,
       (SELECT count(*) FROM tm.owner ANTI JOIN cases ON serial_no=sn) AS missing_cases,
       (SELECT count(*) FROM tm.owner WHERE corp(own_entity_cd) AND firm(own_name) IS NULL)
         AS empty_keys,
       (SELECT count(*) FROM tm.case_file WHERE mark_id_char IS NOT NULL) AS raw_signs,
       count(*) AS cases,count(DISTINCT sn) AS serials,count(mark) AS ascii_signs,
       countif(searchable(mark)) AS searchable,max(filed) AS through_date
FROM cases;

-- @region
SELECT co, count(*) AS key_serials,count(DISTINCT sn) AS serials,
  count(DISTINCT k) AS keys,count(DISTINCT k) FILTER(original) AS first_keys,
  count(DISTINCT sn) FILTER(original) AS first_filings,
  count(DISTINCT sn) FILTER(registrant) AS registration_role,
  count(DISTINCT sn) FILTER(later) AS later_role,
  count(DISTINCT k) FILTER(choices=1) AS unique_keys,
  count(DISTINCT k) FILTER(choices>1) AS ambiguous_keys,
  count(DISTINCT lei) AS unique_lei,count(DISTINCT sn) FILTER(choices=1) AS lei_cases,
  count(DISTINCT lei) FILTER(authority='RA000092') AS national_register,
  count(DISTINCT lei) FILTER(registration_status='ISSUED') AS issued
FROM links GROUP BY co ORDER BY 1;

-- @china
SELECT count(*) AS rows_with_either_field,
  countif(co='CN' AND addr='CN') AS agree,
  countif(co='CN' AND addr IS DISTINCT FROM 'CN') AS jurisdiction_only,
  countif(addr='CN' AND co IS DISTINCT FROM 'CN') AS address_only,
  count(DISTINCT k) FILTER(co='CN' AND addr='CN' AND typ<>'99') AS keys_excluding_other
FROM parties WHERE co='CN' OR addr='CN';

-- @changes
SELECT count(DISTINCT sn) AS cases,
  count(DISTINCT sn) FILTER(later) AS later,
  count(DISTINCT sn) FILTER(has_event) AS asgn,
  count(DISTINCT sn) FILTER(later AND has_event) AS both
FROM (SELECT sn,bool_or(later) AS later FROM roles WHERE co='CN' GROUP BY 1)
LEFT JOIN (SELECT DISTINCT sn,true AS has_event FROM dates) USING(sn);

-- @names
WITH roster AS (
 SELECT DISTINCT src,seller,k,pk,country FROM vendors
)
SELECT src,count(DISTINCT seller) AS ids,
 count(DISTINCT seller) FILTER(k IN (SELECT k FROM roles WHERE co='CN'))
   AS same_key_any_role,
 count(DISTINCT seller) FILTER(k IN (SELECT k FROM roles WHERE co='CN' AND original))
   AS same_key_first,
 count(DISTINCT seller) FILTER(pk IN (SELECT k FROM roles WHERE co='CN'))
   AS same_parent_key,
 count(DISTINCT seller) FILTER(k IN (SELECT k FROM us_titles) AND country IN ('USA','US'))
   AS us_key,
 count(DISTINCT seller) FILTER(country IN ('USA','US')) AS local_ids
FROM roster GROUP BY src ORDER BY 1;

-- @budget
WITH all_rows AS (
 SELECT 'prime' AS src,fy,day,award,seller,amount,wording FROM prime
 UNION ALL SELECT 'sub',NULL,day,award,seller,amount,wording FROM sub
)
SELECT src,fy,count(*) AS rows_seen,min(day) AS earliest,max(day) AS latest,
 countif(amount>0) AS positive,
 countif(amount>0 AND valid_id(seller) AND nullif(trim(award),'') IS NOT NULL) AS keyed,
 countif(amount>0 AND valid_id(seller) AND nullif(trim(award),'') IS NOT NULL
         AND nullif(trim(wording),'') IS NOT NULL) AS with_description
FROM all_rows GROUP BY 1,2 ORDER BY 1,2;

-- @eligible
SELECT src,count(*) AS rows_seen,count(DISTINCT row_id) AS ids,
 count(DISTINCT award) AS prime_keys,count(DISTINCT seller) AS sellers
FROM eligible GROUP BY 1 ORDER BY 1;

-- @screens
WITH stage AS (
 SELECT arm,count(*) AS rows_seen,count(DISTINCT sn) AS serials,
        count(DISTINCT mark) FILTER(searchable(mark)) AS signs
 FROM universe JOIN cases USING(sn) GROUP BY 1
), titled AS (
 SELECT arm,count(DISTINCT sn) AS registered,count(DISTINCT mark) AS registered_signs
 FROM roster GROUP BY 1
)
SELECT arm,rows_seen,serials,signs,registered,registered_signs
FROM stage JOIN titled USING(arm) ORDER BY arm;

-- @mentions
SELECT arm,src,count(DISTINCT k) AS keys,count(DISTINCT mark) AS signs,
       count(DISTINCT award) AS prime_keys,count(DISTINCT seller) AS ids
FROM named WHERE arm<>'control' GROUP BY arm,src ORDER BY 1,2;

-- @funnels
SELECT (SELECT count(*) FROM stable) AS stable_prime_keys,
 (SELECT count(*) FROM lexicon) AS dictionary,
 (SELECT count(*) FROM texts) AS descriptions,
 (SELECT count(DISTINCT mark) FROM named WHERE arm='CN' AND src='prime'
    AND length(firm(mark))>=5) AS length_screen,
 (SELECT count(DISTINCT mark) FROM sole) AS single_key,
 (SELECT count(DISTINCT mark) FROM distinctive) AS name_includes_sign,
 (SELECT count(DISTINCT award) FROM distinctive) AS sign_awards,
 (SELECT count(DISTINCT (award,mark)) FROM distinctive) AS sign_pairs,
 (SELECT count(*) FROM doubles) AS co_mentions,
 (SELECT count(DISTINCT award) FROM doubles) AS co_awards,
 (SELECT count(DISTINCT lei) FROM doubles) AS co_lei,
 (SELECT count(*) FROM mentions WHERE mark IN ('ZXQTRNPLV','QXVPLNKRT')) AS sentinels;

-- @indirect
SELECT src,count(DISTINCT lei) AS children,count(DISTINCT parent) AS parents,
 count(DISTINCT k) AS keys,count(DISTINCT mark) AS signs,count(DISTINCT award) AS prime_keys
FROM indirect GROUP BY 1 ORDER BY 1;

-- @coverage
SELECT (SELECT count(*) FROM groups WHERE parent_co='CN' AND child_co<>'CN') AS foreign_children,
  count(DISTINCT lei) AS title_children,count(DISTINCT parent) AS title_parents,
  count(DISTINCT k) AS keys,count(DISTINCT co) AS jurisdictions,count(DISTINCT sn) AS titles,
  (SELECT count(DISTINCT mark) FROM shortlist) AS review_marks,
  (SELECT count(*) FROM shortlist) AS review_pairs
FROM chains;

-- @former
SELECT co,src,count(DISTINCT k) AS overseas,count(DISTINCT sn) AS serials,
       count(DISTINCT us_key) AS local_keys,count(DISTINCT seller) AS ids
FROM handovers GROUP BY 1,2 ORDER BY 1,2;

-- @parents
SELECT count(DISTINCT k) AS domestic_keys,count(DISTINCT seller) AS ids,
       count(DISTINCT lei) AS parents,sum(n) AS rows_seen,
       (SELECT count(DISTINCT k) FROM reported) AS us_holder_keys,
       (SELECT count(DISTINCT sn) FROM reported) AS us_titles
FROM vendor_parents;

-- @align
WITH found AS (
 SELECT e.* FROM sub e SEMI JOIN reported r
 ON e.seller=r.seller AND firm(e.label)=r.k AND firm(e.parent)=r.pk AND r.src='sub'
)
SELECT count(*) AS reports,count(DISTINCT report) AS ids,count(DISTINCT subnumber) AS numbers,
 count(DISTINCT buyer) AS buyers,count(DISTINCT award) AS awards,count(DISTINCT seller) AS sellers,
 count(DISTINCT duns) AS duns,min(day) AS start_date,max(day) AS end_date,
 countif(site='USA' AND country='USA' AND fund='097' AND state='CA') AS domestic,
 sum(amount)::VARCHAR AS face_total FROM found;

-- @align_history
SELECT count(*) AS reports,count(DISTINCT parent) AS parent_labels,
 count(DISTINCT (award,subnumber)) AS award_number_pairs,
 countif(day<DATE '2015-03-31' AND contains(upper(parent),'CHINA')) AS china_before_notice
FROM sub WHERE firm(label)='ALIGNAEROSPACELLC';

-- @peers
SELECT arm,(SELECT count(*) FROM anchors a WHERE a.arm=p.arm) AS candidates,
 count(*) AS pairs,count(DISTINCT (co,k)) AS keys,count(DISTINCT mark) AS signs,
 countif(description) AS in_text,countif(label_sign) AS in_name,countif(legal_key) AS legal,
 countif(description AND NOT label_sign AND NOT legal_key) AS text_only,
 countif(spellings>1) AS shared_sign,
 count(lawyers) AS counsel,countif(lawyers>1) AS shared_counsel,
 count(offices) AS office,countif(offices>1) AS shared_office
FROM paired_flags p GROUP BY arm ORDER BY 1;

-- @sensitivity
-- Keep the match intact. A short or shared sign on either side removes the pair.
WITH retained AS (
 SELECT stratum,idx FROM paired_flags GROUP BY stratum,idx
 HAVING count(DISTINCT arm)=2 AND bool_and(spellings=1 AND length(firm(mark))>=6)
)
SELECT arm,count(*) AS pairs,countif(description) AS in_text,
 countif(label_sign) AS in_name,countif(legal_key) AS legal,
 countif(description AND NOT label_sign AND NOT legal_key) AS text_only
FROM paired_flags SEMI JOIN retained USING(stratum,idx) GROUP BY arm ORDER BY 1;

-- @discordance
SELECT count(*) AS paired,countif(c.description AND p.description) AS both_text,
 countif(c.description AND NOT p.description) AS mainland_text,
 countif(p.description AND NOT c.description) AS peer_text,
 countif(c.label_sign AND p.label_sign) AS both_names,
 countif(c.label_sign AND NOT p.label_sign) AS mainland_names,
 countif(p.label_sign AND NOT c.label_sign) AS peer_names
FROM paired_flags c JOIN paired_flags p USING(stratum,idx)
WHERE c.arm='CN' AND p.arm='peer';

-- @benchmark
SELECT (SELECT count(*) FROM baseline) AS cases,
 (SELECT count(*) FROM applicants WHERE co='US') AS us,
 (SELECT count(*) FROM applicants WHERE co<>'US') AS other,
 (SELECT count(*) FROM applicants WHERE co='CN') AS mainland,
 count(*) AS common_ultimate FROM applicants l JOIN applicants r USING(parent)
WHERE l.co<>'US' AND r.co='US';

-- @collisions
SELECT kind,count(*) AS comparisons,countif(same_group) AS shared_group,
 countif(co='CN') AS mainland_pairs FROM cross_pairs GROUP BY 1 ORDER BY 1;

-- @prior
WITH nodes AS (SELECT DISTINCT source,kind,k,mark FROM prior),
 dates AS (SELECT DISTINCT mark FROM mentions WHERE src='prime')
SELECT source,count(*) AS nodes,countif(searchable(mark)) AS eligible,
 countif(mark IN (SELECT mark FROM dates)) AS in_prime,
 countif(k IN (SELECT k FROM roles WHERE co='CN')) AS mainland_key,
 countif(k IN (SELECT k FROM vendors WHERE k IS NOT NULL)) AS recipient_key
FROM nodes GROUP BY source ORDER BY 1;

-- @patents
SELECT (SELECT count(*) FROM history) AS filings,(SELECT count(*) FROM ip_keys) AS patent_keys,
 count(DISTINCT r.k) AS shared_keys,count(DISTINCT r.sn) AS shared_cases,
 count(DISTINCT r.k) FILTER(v.src='prime') AS prime_keys,
 count(DISTINCT r.k) FILTER(v.src='sub') AS sub_keys
FROM roles r JOIN ip_keys i USING(k) LEFT JOIN vendors v USING(k) WHERE r.co='CN';

-- @device
SELECT (SELECT count(DISTINCT (importer,maker,lid)) FROM imports) AS global_triples,
 (SELECT count(DISTINCT (importer,maker,lid)) FROM imports WHERE co='CN') AS mainland_triples,
 (SELECT count(DISTINCT (importer,maker,lid)) FROM provider) AS us_supplier_triples,
 (SELECT count(DISTINCT pre) FROM provider) AS submissions,
 (SELECT count(DISTINCT di) FROM labeled) AS importer_label,
 (SELECT count(DISTINCT maker) FROM labeled) AS candidate_makers,
 count(DISTINCT maker) AS mark_makers,count(DISTINCT importer) AS importers,
 count(DISTINCT pre) AS submissions_after,count(DISTINCT di) AS label_after,
 (SELECT count(DISTINCT code) FROM models) AS codes,
 (SELECT count(*) FROM device_hits) AS code_hits
FROM factory;

-- @device_products
SELECT pre,count(DISTINCT di) AS ids,count(DISTINCT sn) AS maker_titles,min(pub) AS published
FROM factory GROUP BY pre ORDER BY 1;

-- @checks
SELECT mark,count(*) AS awards,count(DISTINCT seller) AS ids,countif(brand) AS label_sign,
 countif(holder) AS holder_key FROM focus GROUP BY mark ORDER BY 1;

-- @expired
SELECT era,count(*) AS actions,count(DISTINCT award) AS awards FROM lexmark GROUP BY era ORDER BY 1;

-- @industrial
WITH picked AS (
 SELECT DISTINCT s.seller,s.k FROM vendor_parents s WHERE s.src='sub'
)
SELECT p.k AS company,count(*) AS reports,count(DISTINCT report) AS ids,
 count(DISTINCT subnumber) AS numbers,count(DISTINCT award) AS awards,
 count(DISTINCT buyer) AS buyers,count(DISTINCT duns) AS duns,
 countif(fund='097' AND site='USA') AS domestic,countif(parent IS NULL) AS no_parent_name,
 sum(amount)::VARCHAR AS face_total,min(day) AS earliest,max(day) AS latest
FROM sub s JOIN picked p ON s.seller=p.seller AND firm(s.label)=p.k
WHERE p.k IN ('LINDEHYDRAULICSCORP','ZHONGDINGUSAINC') GROUP BY 1 ORDER BY 1;

-- @dematic
SELECT count(*) AS actions,count(DISTINCT award) AS awards,count(DISTINCT seller) AS ids,
 count(DISTINCT cage) AS codes,countif(amount=0) AS zero,countif(amount<0) AS negative,
 countif(amount>0) AS positive,count(DISTINCT award) FILTER(amount>0) AS positive_awards,
 countif(fund='097' AND origin='USA' AND amount>0) AS us_origin_positive,
 (sum(amount) FILTER(amount>0))::VARCHAR AS positive_total,sum(amount)::VARCHAR AS net,
 (SELECT count(DISTINCT sn) FROM us_titles WHERE k='DEMATICCORP') AS us_titles,
 (SELECT count(*) FROM sub WHERE firm(label)='DEMATICCORP') AS sub_reports
FROM prime WHERE firm(label)='DEMATICCORP';

-- @dematic_history
SELECT parent_id=seller AS self,count(*) AS actions,countif(amount>0) AS positive,
       (sum(amount) FILTER(amount>0))::VARCHAR AS positive_total,min(day) AS first_seen,
       max(day) AS last_seen,countif(firm(raw_parent)=firm(parent)) AS fields_agree
FROM prime WHERE firm(label)='DEMATICCORP' GROUP BY 1 ORDER BY 1;

-- @dematic_options
SELECT count(*) AS actions,countif(amount>0) AS positive,sum(amount)::VARCHAR AS within_window,
       count(DISTINCT seller) AS ids,count(DISTINCT parent) AS parents
FROM prime WHERE piid='W912NW24P0017' AND firm(label)='DEMATICCORP';

-- @dji
SELECT p.origin,count(*) AS actions,count(DISTINCT p.award) AS awards,
 countif(d.row_id IS NOT NULL) AS co_mentions
FROM prime p JOIN mentions m ON p.action_id=m.row_id AND m.src='prime' AND m.mark='DJI'
LEFT JOIN doubles d ON p.action_id=d.row_id GROUP BY 1 ORDER BY 1;

-- @other_submissions
SELECT x.submissionNumber AS submission,count(DISTINCT di) AS ids FROM factory f
JOIN di.submissions x ON x.primaryDI=f.di AND x.submissionNumber<>f.pre
GROUP BY 1 ORDER BY 1;

-- @handover_sales
SELECT count(DISTINCT h.us_key) AS us_keys,count(DISTINCT h.seller) AS sellers,
 count(DISTINCT p.award) AS awards,count(DISTINCT p.action_id) AS actions,
 count(DISTINCT p.seller) FILTER (WHERE h.incorporated=p.state) AS state_agreement
FROM handovers h JOIN prime p ON h.seller=p.seller AND h.us_key=firm(p.label)
WHERE h.src='prime' AND h.co='CN' AND p.amount>0;

-- @owner_screen
WITH holders AS (SELECT DISTINCT k FROM parties WHERE co='CN' AND addr=co AND typ<>'99')
SELECT count(DISTINCT r.k) AS keys_in_title_roles,
 count(DISTINCT r.k) FILTER (h.k IS NOT NULL) AS strict_keys,
 count(DISTINCT r.sn) FILTER (h.k IS NOT NULL) AS strict_filings,
 count(DISTINCT r.lei) FILTER (h.k IS NOT NULL) AS strict_lei
FROM links r LEFT JOIN holders h USING(k) WHERE r.co='CN' AND (registrant OR later);

-- @linked_groups
WITH assignments AS (
 SELECT overseas,domestic,same_group,bool_or(kind='prefix') AS prefix,
        bool_or(kind='counsel') AS counsel,bool_or(kind='office') AS office
 FROM cross_pairs GROUP BY 1,2,3
)
SELECT prefix,counsel,office,count(*) AS comparisons,countif(same_group) AS same
FROM assignments GROUP BY 1,2,3 ORDER BY 1,2,3;

-- @issuer_office
SELECT count(*) AS exceptions,countif(reason='NO_KNOWN_PERSON') AS no_known_person
FROM reg.repex WHERE lei='5299005KY91C4C6U9H17';

-- @german
SELECT count(*) AS actions,count(DISTINCT award) AS awards,
 countif(amount>0) AS positive,count(DISTINCT award) FILTER(amount>0) AS positive_awards,
 countif(amount>0 AND firm(parent)='KIONGROUPAG') AS named,
 countif(amount>0 AND seller=parent_id) AS self,(sum(amount) FILTER(amount>0))::VARCHAR AS total
FROM prime WHERE firm(label)='STILLGESELLSCHAFTMITBESCHRANKTERHAFTUNG' AND country='DEU';

-- @parent_switches
WITH repeated AS (
 SELECT seller,award,
  min(day) FILTER(valid_id(parent_id) AND seller<>parent_id) AS external_day,
  max(day) FILTER(seller=parent_id) AS self_day,count(DISTINCT day) AS days
 FROM prime SEMI JOIN stable USING(award,seller)
 WHERE amount>0 AND nullif(trim(wording),'') IS NOT NULL AND country='USA'
 GROUP BY 1,2
)
SELECT count(*) AS us_awards,countif(days>1) AS multiple_days,
 countif(external_day<self_day) AS external_before_self,
 count(DISTINCT seller) FILTER (external_day<self_day) AS ids FROM repeated;

-- @parent_screen
SELECT src,count(*) AS entries,count(DISTINCT id) AS ids,count(DISTINCT seller) AS sellers,
 count(DISTINCT pk) AS parents,countif(amount>0) AS positive,
 countif(amount>0 AND dated) AS dated,
 count(DISTINCT seller) FILTER(amount>0 AND dated) AS dated_sellers,
 count(DISTINCT pk) FILTER(amount>0 AND dated) AS dated_parents,
 count(DISTINCT seller) FILTER(amount>0 AND dated AND country IN ('USA','US')) AS us_sellers,
 countif(amount>0 AND dated AND raw_pk=pk) AS same_raw,
 countif(amount>0 AND dated AND k IN (SELECT k FROM us_titles)) AS us_title
FROM marked_parents GROUP BY 1 ORDER BY 1;

-- @vintage
SELECT k,count(*) AS actions,countif(found) AS matched,countif(same_name) AS names,
 countif(same_raw) AS raw_names,countif(same_id) AS ids,countif(same_value) AS amount_origin,
 countif(parent_id=seller) AS self_id
FROM snapshot GROUP BY k ORDER BY 1;

-- @prime_controls
SELECT firm(label) AS k,fy,count(*) AS actions,count(DISTINCT seller) AS sellers,
 count(DISTINCT parent_id) AS parent_ids,count(DISTINCT cage) AS supplier_codes,
 countif(amount>0) AS positive,countif(amount<0) AS reductions,
 countif(amount>0 AND origin='USA' AND fund='097') AS domestic,
 countif(firm(label)=firm(parent)) AS self_name,countif(parent_id=seller) AS self_id,
 sum(amount)::VARCHAR AS net
FROM prime WHERE firm(label) IN ('DILLAIRCONTROLSPRODUCTSLLC','PRESTOLITEELECTRICINC',
                                'NORSATINTERNATIONALINC')
GROUP BY 1,2 ORDER BY 1,2;

-- @channel
SELECT series,count(*) AS reports,count(DISTINCT report) AS ids,
 count(DISTINCT seller) AS sellers,count(DISTINCT buyer) AS buyers,
 count(DISTINCT award) AS awards,count(DISTINCT (award,subnumber)) AS pairs,
 count(DISTINCT (buyer,subnumber)) AS buyer_numbers,
 countif(fund='097' AND amount>0) AS positive_defense,
 countif(site='USA') AS us_site,countif(parent IS NULL AND parent_id IS NULL) AS blank,
 min(day) AS earliest,max(day) AS latest,sum(amount)::VARCHAR AS face_total
FROM industrial_reports GROUP BY 1 ORDER BY 1;

-- @starters
SELECT count(*) AS reports,
 countif(seller IN (SELECT seller FROM prime WHERE firm(label)='PRESTOLITEELECTRICINC')) AS prime_id,
 countif(contains_word(wording,'STARTER')) AS starter,
 countif(day BETWEEN '2024-01-01' AND '2026-06-30') AS recent,
 countif(day>'2026-06-30') AS after_interim,
 countif(firm(buyer_name)='OSHKOSHDEFENSELLC') AS oshkosh,
 countif(firm(buyer_name)='HONEYWELLINTERNATIONALINC') AS honeywell
FROM industrial_reports WHERE series='starters';

-- @siblings
WITH same AS (
 SELECT a.* FROM industrial_reports a
 WHERE a.series='aircraft' AND EXISTS (
   SELECT 1 FROM industrial_reports b WHERE b.buyer=a.buyer AND b.award=a.award
      AND b.seller<>a.seller AND b.series='aviation_services'
 )
)
SELECT count(*) AS listings,count(DISTINCT award) AS awards,countif(site='USA') AS us_site,
 countif(words(wording)='AIRCRAFT PARTS') AS parts,sum(amount)::VARCHAR AS face_total,
 (SELECT count(DISTINCT seller) FROM industrial_reports WHERE series='aircraft'
     AND country IN ('CA','CAN') AND state='AB') AS local_ids,
 (SELECT count(*) FROM industrial_reports WHERE series='aircraft'
     AND words(wording)='SERVICES') AS generic,
 (SELECT sum(amount)::VARCHAR FROM industrial_reports WHERE series='aircraft'
     AND words(wording)='SERVICES') AS generic_total
FROM same;

-- @direct_names
WITH candidates AS (
 SELECT DISTINCT k FROM roles WHERE co='CN'
), exact AS (
 SELECT DISTINCT k,seller FROM vendors SEMI JOIN candidates USING(k) WHERE src='prime'
), products AS (
 SELECT DISTINCT k,mark FROM roles JOIN cases USING(sn)
 WHERE co='CN' AND searchable(mark)
)
SELECT count(DISTINCT x.k) AS keys,count(DISTINCT seller) AS ids,
 count(DISTINCT seller) FILTER(country='USA') AS us_ids,
 count(DISTINCT p.action_id) AS entries,
 count(DISTINCT p.action_id) FILTER(p.amount>0) AS positive,
 count(DISTINCT p.action_id) FILTER(p.amount>0 AND contains_word(p.wording,m.mark)) AS sign
FROM prime p JOIN exact x USING(seller) LEFT JOIN products m ON m.k=x.k
WHERE firm(p.label)=x.k;

-- @goods
-- Check the product distinction independent of the assignment events.
SELECT serial_no AS sn,
 bool_or(contains_word(statement_text,'STARTER')) AS starter,
 bool_or(regexp_matches(statement_text,'wire|cable','i')) AS cable
FROM tm.statement WHERE starts_with(statement_type_cd,'GS')
 AND serial_no IN ('73160681','77846905','98510171')
GROUP BY 1 ORDER BY 1;

-- @operator
-- Check the raw name against both the US registration and the issuer disclosure.
-- A longer standardized name on another report does not justify merging IDs.
WITH operator AS (
 SELECT DISTINCT seller,firm(raw_label) AS k FROM prime
 WHERE firm(label)='PRESTOLITEELECTRICINC' AND amount>0
), excluded AS (
 SELECT * FROM sub WHERE firm(label)='PRESTOLITEELECTRICINCORPORATED'
   AND seller NOT IN (SELECT seller FROM operator)
)
SELECT count(DISTINCT o.seller) AS ids,
 count(DISTINCT p.sn) AS registrations,
 count(DISTINCT s.report) AS reports,
 (SELECT count(*) FROM excluded) AS excluded,
 (SELECT count(DISTINCT seller) FROM excluded) AS other_ids
FROM operator o JOIN parties p USING(k) JOIN industrial_reports s USING(seller)
WHERE p.sn IN ('77846905','98510171') AND p.role='30' AND p.co='US' AND p.addr='US'
  AND s.series='starters';

-- @option_fields
SELECT day,amount::VARCHAR AS obligation,
 firm(parent)='KIONGROUPAG' AS kion,parent_id=seller AS self,
 firm(raw_parent)=firm(parent) AS same_raw
FROM prime WHERE piid='W912NW24P0017' AND amount>0 AND firm(label)='DEMATICCORP'
ORDER BY 1;

-- @title_timing
SELECT count(DISTINCT s.report) AS reports,count(DISTINCT s.seller) AS ids,
 max(s.day) AS final_report,count(DISTINCT s.report) FILTER(s.day>=c.registered) AS after_registration
FROM handovers h JOIN sub s ON h.seller=s.seller AND h.us_key=firm(s.label)
JOIN cases c USING(sn) WHERE h.src='sub' AND h.co='CN' AND h.sn='86710837';
