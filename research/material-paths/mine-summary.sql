SELECT current_mine_status, current_mine_type, sum(records) AS registry_records
FROM base.mine_counts GROUP BY ALL ORDER BY 1,2
