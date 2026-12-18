# Which 100 missing publication links should a reviewer check?

## Decision fixed before examining the second cohort

A grants office has time to inspect 100 projects whose records show no linked paper in the two calendar years after the award fiscal year. Which selection would include the most projects that **still have no observed link after five years**? A hit identifies a record for a hypothetical review. A real reviewer might find omitted links, non-paper outcomes or nothing to add.

The [2016 exploration](README.md) suggested a high rate of later links. Freeze one forecast on that group and transfer it unchanged to **new FY2019 R01 projects**. The 2016 follow-up ends in 2021, the same year as the 2019 screen. Stop if fewer than 100 projects qualify. Keep the institutions, awards and individual rankings private.

## Inputs and timing

- Use [one definition](cohort.sql) for both years. Match a unique new parent R01 to a single NIH award. Keep signed fiscal-year obligations including zero. Fail on duplicate project, award or transaction keys in the selected unit. Report unmatched and other HHS projects.
- Use the same 19 annual link files and frozen PubMed snapshot. Deduplicate exact project–PMID pairs. Define the screen by publication years 2017–18 for training and 2020–21 for transfer. The targets use the three further years 2019–21 and 2022–24, respectively.
- Award-year publications, earlier work and undated links do not count toward either window. Keep projects with no links. Report the number with missing dates. Show how many selected hits could disappear if every unknown date supplied a link within five years.
- The source records are later reconstructions. The test withholds the second cohort's outcomes from model selection. It cannot reproduce which links or corrections were visible to an office in 2021. The cohorts can share papers and institutions. Calendar conditions can differ.

## Ranking and prediction

Group the training records by the two institute letters in the core R01 number and the signed award-year obligation band. Use less than $250,000, $250,000 to less than $500,000, and $500,000 or more. Including the zero-dollar records avoids silently changing the sample.

The pooled fraction of persistent gaps is `p = 155 / 711`. For each group with `k` persistent gaps among `n` screened projects, use the posterior mean under a Beta prior centered on `p` with weight 20.

$$
q = \frac{k + 20p}{n + 20}.
$$

An unseen group gets `p`. These bands and the prior weight are fixed choices. Score the top 100 values of `q` against the 100 highest signed obligations and a uniform sample of 100 without replacement. Break both ties by ascending SHA-256 of the ASCII core project number. Use the same candidate set for every rule.

Before scoring, commit this protocol and the digest of the second cohort's candidate IDs, forecasts and two selections. The selection step may see the short-window indicator, institute code and award-year net amount. It must not use later counts, undated counts or project titles. Recompute the digest at scoring and stop on any change.

## Success and limits

The primary rule succeeds if it finds **at least five more persistent gaps than uniform selection in expectation** and at least as many as selecting the largest obligations. Five extra hits per 100 checks is an illustrative minimum useful gain. Report the exact central 95% hypergeometric range under uniform selection. That range describes random selections from this cohort, with no assumption that grants are independent.

Also report the observed gap rate, the mean forecast and mean squared probability error for the grouped and pooled forecasts. Compare them without changing the primary test. Reserve a fresh cohort for any revised rule. A positive test would justify checking whether a human audit resolves gaps. It would give no estimate of the return on a research dollar.
