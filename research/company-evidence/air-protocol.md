# Predicting an industry from the air release list

Exploratory retrospective cross-validation on the previously inspected US TRI 2024 snapshot. Freeze all five folds and the prediction digest before scoring. This is a within-registry diagnostic. Each record supplies its own label.

Include TRI IDs with one primary three-digit manufacturing code (31–33 prefixes). Connect IDs transitively by shared FRS ID or normalized facility or standardized domestic or foreign parent name. Hash the smallest ID in each component into one fold. Train on four folds including silent reporters. Score only IDs with positive fugitive or stack releases. Each gets one guess.

Compare majority, modal industry at the same positive substance count (majority fallback), a presence-only score and that score after one within-fold permutation of lists at fixed count. Score each industry by log frequency plus the sum over distinct observed training-vocabulary chemicals of log smoothed prevalence within industry, adding one success and one failure. Break ties by lowest code.

Require higher accuracy than all controls and a positive lower endpoint for the paired gain over count, using 1,000 component bootstrap draws with fixed predictions. Report mean class recall, unseen lists, singleton and multiple lists, and in-sample ambiguity. No selection by subgroup. Unknown aliases and correlated reporting practices may inflate performance.
