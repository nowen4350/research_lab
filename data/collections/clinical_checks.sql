-- Count identifiers and overlaps only. Never join weekly prices directly to quarterly utilization.
WITH cases AS (
    SELECT pmcid FROM mc.train UNION SELECT pmcid FROM mc.val UNION SELECT pmcid FROM mc.test
), samples AS (
    SELECT series_uid FROM imgs.ct0 UNION ALL SELECT series_uid FROM imgs.ct1
    UNION ALL SELECT series_uid FROM imgs.dx0 UNION ALL SELECT series_uid FROM imgs.dx1
    UNION ALL SELECT series_uid FROM imgs.dx2 UNION ALL SELECT series_uid FROM imgs.dx3
    UNION ALL SELECT series_uid FROM imgs.dx4 UNION ALL SELECT series_uid FROM imgs.dx5
    UNION ALL SELECT series_uid FROM imgs.cr0 UNION ALL SELECT series_uid FROM imgs.cr1
    UNION ALL SELECT series_uid FROM imgs.cr2 UNION ALL SELECT series_uid FROM imgs.cr3
    UNION ALL SELECT series_uid FROM imgs.cr4 UNION ALL SELECT series_uid FROM imgs.cr5
), complete AS (
    SELECT series_uid, count(*) AS instances FROM samples GROUP BY 1
), checks AS (
    SELECT 'Complete DICOM series' AS metric, count(*) AS observed, 14 AS expected
    FROM complete JOIN lidc.series ON series_uid="Series ID"
    WHERE instances="Number of images"::INTEGER
    UNION ALL SELECT 'Sample series with XML', count(*), 13 FROM complete
    SEMI JOIN lidc.reports USING(series_uid)
    UNION ALL SELECT 'LIDC reports matched to series', count(*), 1319 FROM lidc.reports
    SEMI JOIN lidc.series ON series_uid="Series ID"
    UNION ALL SELECT 'NIH boxes matched to image metadata', count(*), 984 FROM nih.boxes
    SEMI JOIN nih.radiographs ON image="Image Index"
    UNION ALL SELECT 'Distinct case report identifiers', count(*), 14489 FROM cases
    UNION ALL SELECT 'Biliary articles shared with MedCaseReasoning', count(*), 3
    FROM cases SEMI JOIN pmc.articles USING(pmcid)
    UNION ALL SELECT 'Global Fund distinct transaction keys', count(DISTINCT "Primary Key"), 99591
    FROM fund.global_fund
    UNION ALL SELECT '2025 NDC overlap', count(DISTINCT ndc), 31654
    FROM base.sdud2025 SEMI JOIN base.nadac2025 USING(ndc)
)
SELECT metric, observed, expected, observed=expected AS matched FROM checks ORDER BY metric
