# Why one chest X-ray dataset appears to have 227 or 326 readers

**The counts reconcile exactly.** In the [Collab-CXR table](https://osf.io/z7apq/), 227 readers contributed 326 experimental sessions. Each of 33 people completed four sessions. Counting sessions as people adds 99. This distinction matters when estimating uncertainty.

[Return to the review study](README.md) · [Calculation](reader_units.py) · [Aggregate results](units.json)

## Check the unit before pooling

[Moehring et al.](https://www.nature.com/articles/s41597-025-05054-0) describe 227 radiologists. The narrative in *Data Records* calls `uid_clean` a radiologist identifier. [Table 1](https://www.nature.com/articles/s41597-025-05054-0/tables/1) is more precise. It assigns `uid_clean` to a radiologist **session**, `experiment_id` to a radiologist and `experiment_session` to the session number. [Nour and Noor](https://www.nature.com/articles/s41598-026-67997-7) report 326 radiologists and discuss the discrepancy.

Using the [five findings and exclusions in the analysis code](https://github.com/RRNour/collab-cxr-adaptive-policy/blob/284c436c20dc42147bf195c7a6eb4a1991f62b71/code/analysis_real_data.py#L209-L246), the pinned table gives the following counts. We excluded reference readers and practice rounds, requiring an algorithm estimate and a CheXbert label.

| Design | Reader IDs | Session IDs | Film reads | Finding assessments |
| --- | ---: | ---: | ---: | ---: |
| 1 | 159 | 159 | 9,540 | 47,700 |
| 2 | 33 | 132 | 7,920 | 39,600 |
| 3 | 35 | 35 | 3,500 | 17,500 |
| Total | **227** | **326** | **20,960** | **104,800** |

Every session ID maps to one reader and one session number and the reverse mapping is unique. Design 2 has session numbers 0 through 3 for each reader. The 324 films yield 13,270 unique reader–film combinations. The [paired study here](README.md) uses Design 3, where each reader has just one session. Its 3,500 reads make 1,750 pairs.

## Does it change the published average?

The [published regression](https://github.com/RRNour/collab-cxr-adaptive-policy/blob/284c436c20dc42147bf195c7a6eb4a1991f62b71/code/analysis_real_data.py#L391-L429) centers observations and groups uncertainty by `uid_clean`. We reproduced the pooled coefficient from cross products, then regrouped. The outcome is absolute distance from **CheXbert report labels** for five findings, a different target from the single-finding US panel comparison. A negative coefficient means a lower error with AI access.

| Center within | Allow correlated errors within | AI coefficient | Standard error | Approximate 95% interval |
| --- | --- | ---: | ---: | ---: |
| Session | Session | −0.001425 | 0.001461 | −0.004289 to 0.001438 |
| Session | Reader | −0.001425 | 0.001288 | −0.003951 to 0.001100 |
| Reader | Reader | −0.001425 | 0.001288 | −0.003951 to 0.001100 |
| Reader | Reader and film | −0.001425 | 0.001488 | −0.004342 to 0.001491 |

Every interval includes zero. A reader can make related errors across sessions. Different readers can struggle with the same film. The crossed check adds the reader and film variances and subtracts their intersection once. It illustrates a second possible source of dependence. It gives no verdict on whether a particular reader benefits.

We matched the original [outcome and difficulty adjustment](https://github.com/RRNour/collab-cxr-adaptive-policy/blob/284c436c20dc42147bf195c7a6eb4a1991f62b71/code/analysis_real_data.py#L244-L266) and small-sample variance correction. Each session has equal numbers of assessments with and without AI. The alternative centering gives the same estimate here. The replay uses normal tail probabilities. A separate least-squares check with the authors' Student t convention gave p = 0.32922 for session clusters and 0.26859 for reader clusters. These descriptive checks concern the pooled regression only. They do not re-evaluate the learned display policy or establish equivalence between clinical workflows.

## Repeat

With [the pinned table installed](README.md#replay), run `uv run --locked python research/second-read/reader_units.py --check`. It verifies both directions of the identifier mapping, design counts and regression summaries. No crosswalk leaves memory. This is an exploratory check of one release of the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) dataset, derived from the public records and cited code.
