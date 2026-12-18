-- Add the directed paper graph without changing any question or note.
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS paper_links (
    question_id TEXT NOT NULL REFERENCES questions(id),
    source TEXT NOT NULL,
    relation TEXT NOT NULL CHECK (relation IN ('cites','first_read','lead','supported_by','challenged_by')),
    target TEXT NOT NULL CHECK (target <> source),
    snapshot TEXT,
    author TEXT,
    locator TEXT,
    reason TEXT,
    PRIMARY KEY (question_id,source,relation,target),
    CHECK (CASE WHEN relation = 'cites'
        THEN snapshot IS NOT NULL AND author IS NULL AND locator IS NULL AND reason IS NULL
        ELSE snapshot IS NULL AND author IS NOT NULL AND locator IS NOT NULL AND reason IS NOT NULL
    END)
) STRICT, WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS paper_outgoing ON paper_links(source,relation);
CREATE INDEX IF NOT EXISTS paper_incoming ON paper_links(target,relation);
CREATE UNIQUE INDEX IF NOT EXISTS first_paper ON paper_links(question_id,source)
WHERE relation='first_read';

-- Keep paper-to-paper checks and old notebooks intact. The locator for a
-- dataset points into the source article, where the authors describe its use.
CREATE TABLE IF NOT EXISTS dataset_links (
    question_id TEXT NOT NULL REFERENCES questions(id),
    source TEXT NOT NULL,
    target TEXT NOT NULL CHECK (target GLOB 'data:*:*'),
    author TEXT NOT NULL,
    locator TEXT NOT NULL,
    reason TEXT NOT NULL,
    PRIMARY KEY (question_id,source,target)
) STRICT, WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS dataset_reports ON dataset_links(target,source);
CREATE VIEW IF NOT EXISTS research_links AS
    SELECT question_id,source,relation,target,snapshot,author,locator,reason FROM paper_links
    UNION ALL
    SELECT question_id,source,'uses_data',target,NULL,author,locator,reason FROM dataset_links;
COMMIT;
