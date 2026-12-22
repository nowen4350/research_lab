# Does a shared adjustment travel to a new country?

This is exploratory. We have already inspected [all four cohorts](forecast.md). The industry split may have made distance groups too small. Test whether sharing a distance adjustment across sectors avoids that problem.

Hold out each country in turn from every past outcome count. Use the same baseline features for the target country, including its observed RCA trend, and the same prior cohorts, shrinkage and five-year crossing definition. Use only completed earlier cohorts outside that country in the pooled rate and every nested rate. The released country features themselves can use world aggregates. This checks transfer of outcome frequencies, with no claim of a fully independent data release.

Compare industry with (a) its existing within-industry distance split and (b) the industry probability plus half the difference between distance-only and simple probabilities, clipped to [0,1]. This is a fixed compromise, not a fitted coefficient. Use the parallel one-million-dollar outcome. Check each algorithm on the full pooled history as well, requiring the old forecasts to match before interpreting the new ones.

Report reductions in mean Brier loss per 1,000 against industry, by year and pooled, and show the medical subset separately. Give a central 95% range from 5,000 country resamples with forecasts fixed. Require improvement on the main outcome in all four years and a positive lower endpoint to prioritize a future replication. A loss against industry even if a rule beats the split is insufficient.
