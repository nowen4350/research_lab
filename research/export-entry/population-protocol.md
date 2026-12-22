# What population is a ten-slot budget meant to serve?

After inspecting the [gap audit](persistence.md), we saw that four territories accounted for 63 of the 120 unresolved rows with larger industry-model weight. These sensitivity analyses are post hoc. Leave the original population and all predictions unchanged.

Keep complete country-year queues in three comparison sets. First use the Atlas location table's current in_rankings flag. This is a retrospective subset, potentially informed by later conditions. Then use two baseline-year comparisons, at least $10 billion and at least $100 billion in exports, matching the existing model's size bins. Include all years for which a country meets that baseline condition. Keep every candidate, including unresolved outcomes, in the retained lists.

Check both the original endpoint and the sustained $1 million test. Compare the industry model with the exact sort. Show attribution of unresolved rows by the Atlas flag, the number of retained queues, confirmed yields, paired missingness bounds, resampling by country and direction by cohort. Do not choose a preferred population by score. Keep the earlier rule requiring consistent direction and both ranges excluding zero. Report any mismatch with the prior all-queue results as a failure.
