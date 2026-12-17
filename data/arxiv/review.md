# Does a shared DOI mean two records describe the same work?

**A one-to-one match can still be wrong.** The only arXiv record pointing to `10.1002/ijop.12622` in this release describes [option pricing](https://arxiv.org/abs/1709.00468). The only PubMed record with that DOI describes [marital quality](https://pubmed.ncbi.nlm.nih.gov/31729030/). An exact identifier match is a place to start reading.

## Check all candidate pairs

The [DOI comparison](bridge-316.json) produced 184,775 pairs. We kept the identifiers fixed and checked the two titles for each pair. A pair is ambiguous here if at least one side has multiple records for its DOI.

| Title comparison, in order | One-to-one | Ambiguous |
| --- | ---: | ---: |
| Same nonempty sequence of normalized words | 134,549 | 238 |
| Too few longer words to compare | 72 | 1 |
| At least one longer word in common | 49,207 | 323 |
| No longer word in common | 295 | 90 |
| **Pairs** | **184,123** | **652** |

[Code](bridge.py) · [Counts](titles-316.json) · [Reproduction steps](README.md#look-for-related-pubmed-records)

We applied Unicode NFKC normalization and case folding, then split each title into runs of letters and numbers. After checking sequence equality, we required at least two distinct words of four or more characters on each side. This last comparison ignores order and duplicates. The cutoff is a simple reading aid chosen during exploration.

A reviewer looking for discrepancies could start with **90 of 652** ambiguous pairs (13.8%) and **295 of 184,123** one-to-one pairs (0.16%). Those percentages measure a property of the titles. They cannot estimate the fraction of false links. Translations, rewritten titles and short acronyms can hide genuine matches. A shared generic word can hide a mismatch. Several pairs can come from one DOI.

## Three reasons to keep records separate

1. **Related versions.** The [2017 workshop preprint](https://arxiv.org/abs/1711.05775) and a [revised preprint](https://arxiv.org/abs/1708.09427) share a DOI with [one journal article](https://pubmed.ncbi.nlm.nih.gov/31467326/). The workshop abstract describes averaging three models for a mammography classification result. The revised preprint and journal abstract describe four. The papers report overlapping data sources and use different names for the image collections. Keep version-specific results. Shared test images and independence would require further checks.
2. **Different subjects.** Nine preprints point to the DOI of a [gait analysis study](https://pubmed.ncbi.nlm.nih.gov/21435355/). Two of the preprints concern [particle shapes](https://arxiv.org/abs/1012.4537) and [graph counting](https://arxiv.org/abs/1103.0080). The arXiv landing pages themselves list that related DOI. The search does not identify how the association arose.
3. **Publication status.** A [retracted publication](https://pubmed.ncbi.nlm.nih.gov/27922832/) and an [expression of concern](https://pubmed.ncbi.nlm.nih.gov/31977170/) share a DOI in this PubMed snapshot. The notice is information about the study. Treating it as another experiment would be misleading.

## A bounded follow-up

The mammography example motivated this review. Exclude that DOI and select 16 other DOIs in each direction of ambiguity by a fixed hash. This includes all 16 DOIs with multiple PubMed records and 16 of the remaining 301 with multiple preprints. There are no two-sided ambiguities in these versions. The sample has **32 DOIs, 55 arXiv IDs, 48 PMIDs and 71 pairs**.

Run the query in DuckDB from the repository root after creating `.local/publication-links.parquet`. Inspect every candidate for a selected DOI together.

```sql
WITH groups AS (
    SELECT DISTINCT doi,
           CASE WHEN arxiv_n > 1 THEN 'many_arxiv' ELSE 'many_pubmed' END AS direction
    FROM '.local/publication-links.parquet'
    WHERE (arxiv_n > 1 OR pubmed_n > 1)
      AND doi <> '10.1038/s41598-019-48995-4'
), chosen AS (
    SELECT *, row_number() OVER (
        PARTITION BY direction ORDER BY sha256('audit-316-v1:' || doi), doi
    ) AS position
    FROM groups
)
SELECT direction, position, doi, preprint, article, arxiv_version, pubmed_snapshot
FROM chosen JOIN '.local/publication-links.parquet' USING (doi)
WHERE position <= 16
ORDER BY direction, position, preprint, article;
```

The examples above were selected during exploration. We have not adjudicated every pair. A later review should record three judgments separately. Is this the same publication? Does it use the same observations? Is there a correction, concern or retraction? Keep the source for each judgment and allow an unknown answer.
