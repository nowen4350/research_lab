-- Post-score diagnostic. Reuse must cross recipient IDs in the same product code.
WITH observed AS (
    SELECT e.award, e.psc, e.description, e.buyer,
        trim(upper(regexp_replace(coalesce(a.psc_label,''),'\s+',' ','g'))) AS label,
        IF(e.psc IN ('5961','5962','5998'), 'component', 'other') AS sector
    FROM eligible e JOIN annual a ON e.action_id=trim(a.action_id)
), marked AS (
    SELECT *, count(DISTINCT buyer) OVER (PARTITION BY psc,description) AS recipient_count,
        description<>'' AND description=label AS same_label,
        len(list_filter(regexp_extract_all(description, '\b[A-Z0-9]{5,}\b'),
            lambda x: regexp_matches(x,'[0-9]') AND regexp_matches(x,'[A-Z]'))) > 0 AS mixed
    FROM observed
), by_award AS (
    SELECT sector, award, count(*) AS actions,
        bool_and(same_label) AS label_only,
        bool_and(description<>'' AND recipient_count>=2) AS shared_by_two,
        bool_and(description<>'' AND recipient_count>=5) AS shared_by_five,
        bool_or(mixed) AS any_mixed_token
    FROM marked GROUP BY sector,award
)
SELECT sector, count(*) AS awards, sum(actions)::BIGINT AS actions,
    countif(label_only) AS label_only, countif(shared_by_two) AS shared_by_two,
    countif(shared_by_five) AS shared_by_five, countif(any_mixed_token) AS any_mixed_token
FROM by_award GROUP BY sector ORDER BY sector
