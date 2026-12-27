# Where should the machines go if the hourly data are wrong?

**Five modeled annual energy totals agree with a Chinese regional report. The sum of all five modeled peaks still falls short of the reported simultaneous peak.** No rearrangement of hours will fix that on a common measurement basis. We can instead ask which equipment placement protects service against every ordering consistent with specified totals.

## National check

The [Scientific Data study](https://pmc-oa-opendata.s3.amazonaws.com/PMC13333899.1/PMC13333899.1.pdf#page=7) reconstructs demand in 31 mainland regions using weather, typical days and annual information. Its [national check](https://pmc-oa-opendata.s3.amazonaws.com/PMC13333899.1/PMC13333899.1.pdf#page=11) uses months. The [workbook](https://ndownloader.figshare.com/files/62989387) supplies 8,784 aligned 2024 hours in GWh. Each one-hour energy observation in GWh has the same numerical value as average GW. No regional observations are missing. We sum the 31 curves before taking a maximum.

The [frozen rule](power-plan.md#two-checks-for-china) gives the original 9,854 TWh profile the [official 9,852.1 TWh](https://www.nea.gov.cn/20250120/4f7f249bac714e7693adecac996d742f/c.html) total by multiplying every observation by the same ratio. The resulting 1,487.65 GW maximum is 2.53% above 1,451 GW inferred from [1,508 GW less a 57 GW increase](https://www.nea.gov.cn/20250731/83ffa46373ec42dd99e0e3271028c151/c.html). The difference is inside the specified 3% tolerance. There are 137 hours above 95% of the reconstructed maximum. That is outside the 10–99 range used to interpret a [general press account](https://finance.sina.com.cn/wm/2025-08-30/doc-infntvsn0219515.shtml). Both predictions came through, including the expected duration miss. The second observation is a warning, not a measured 2024 forecast error. The underlying account covers multiple years. The official maximum may use shorter intervals and a different population.

| Hypothetical regional ceiling for the national curve | Hours above it already | Hours leaving less than 2.5% | Less than 5% | Less than 10% |
|---|---:|---:|---:|---:|
| Reconstructed maximum | 0 | 47 | 137 | 554 |
| Published comparison | 46 | 135 | 306 | 807 |

These are sensitivity checks on the same historical shape. The 46 exceedances show the inconsistency created by substituting the lower maximum. No Chinese system outage is inferred. We did not apply the eight US forecast buffers to this synthetic series.

## The regional check

After scoring we compared **every jurisdiction** in [table 1-2 of the July 2025 eastern region report](https://www.nrdc.cn/Public/uploads/2025-07-22/687eeae03adf7.pdf#page=7). This second check uses the unscaled provincial series and 2024 report values. Annual totals agree at shown precision for the five local rows. Annual electricity is an input to the reconstruction, so this agreement says little about timing.

| Locality | Annual TWh | Reported peak GW | Modeled peak GW |
|---|---:|---:|---:|
| Jiangsu | 848.7 | 147.06 | 139.98 |
| Zhejiang | 678.0 | 123.34 | 117.93 |
| Anhui | 359.8 | 63.54 | 61.75 |
| Fujian | 333.1 | 54.33 | 53.70 |
| Shanghai | 198.4 | 40.30 | 40.23 |
| Sum of local rows | 2,418.0 | 428.57 | 413.59 |
| Region | 2,418.6 | 421.00 | 409.78 |

The reported annual regional sum exceeds the five local entries by 0.6 TWh. Six independently rounded numbers at 0.1 TWh can account for at most 0.3 TWh. The report labels the regional high as a dispatch figure. Possible explanations include reporting boundaries, different intervals or a transcription error. For the conditional model below we keep **the five local annual numbers**, drop the inconsistent regional energy figure, and make the additional assumption that the six peak numbers are comparable one-hour observations.

There is direct evidence of a boundary problem. [The August report](https://jsb.nea.gov.cn/dtyw/jgdt/202409/t20240914_269559.html) in Jiangsu calls 147.06 GW a whole-grid maximum (全网最高用电负荷). The [September](https://jsb.nea.gov.cn/dtyw/jgdt/202410/t20241015_270827.html), [October](https://jsb.nea.gov.cn/dtyw/jgdt/202411/t20241114_272302.html), [November](https://jsb.nea.gov.cn/dtyw/jgdt/202412/t20241217_274060.html) and [December](https://jsb.nea.gov.cn/dtyw/jgdt/202501/t20250120_275540.html) reports give 135.827 GW under the dispatch label (调度用电最高负荷). December annual use of 848.693 TWh agrees with the local table. Substituting the dispatch number alone pushes the sum of all five maxima to 417.337 GW, below 421. A different boundary would have to be applied throughout. [Shanghai](https://hdj.nea.gov.cn/xxgk/fdzdgknr/jgsx/nyfw/202506/P020250606526391042342.pdf#page=1) reports 40.30 GW and [Zhejiang](https://www.nea.gov.cn/2024-12/06/c_1310787440.htm) reports about 123 GW on its whole-society measure.

The [Jiangsu regulator](https://www.nea.gov.cn/2024-08/30/c_1310785456.htm) timestamps 136.2 GW on July 8 at 13:15 and 147.1 GW on August 5 at 11:15. The corresponding workbook hours starting at 13:00 and 11:00 give 126.62 and 131.17. Even the day's maximum is only 128.24 and 135.45. Fifteen-minute readings need not equal hourly means. The model puts the province's own maximum on August 9.

## The cost of choosing a shape

In the following illustration let each local peak in the report cap total consumption there. Install interruptible computing equal to 5% of that peak at each location. The contract lets the processors use positive demand headroom, with instant workload migration. Change only the reconstruction.

| Hourly input | Annual TWh | Simultaneous peak GW | Average usable GW | Minimum usable GW |
|---|---:|---:|---:|---:|
| Original | 2,418.0 | 409.78 | 21.425 | 17.977 |
| Multiply to hit local peaks | 2,506.7 | 424.68 | 21.382 | 3.891 |
| Scale around each mean to hit local peaks | 2,418.0 | 424.50 | 21.388 | 4.069 |

The final transformation leaves each local annual total unchanged and keeps all loads positive. Neither adjustment matches 421. In the first row the 17.977 GW minimum is **impossible under the common-peak assumption**. At the regional peak there is at most 428.57 − 421 = 7.57 GW of aggregate headroom. A more persuasive model would have to explain the load boundaries and the coincidence, beyond fitting each peak.

## What the totals alone permit

Let Pᵢ be the five reported local peaks, T the simultaneous maximum, bᵢ installed processing capacity, Dᵢₜ demand and Δ = ΣPᵢ − T. Every hour has residual rᵢₜ = Pᵢ − Dᵢₜ ≥ 0, with Σrᵢₜ ≥ Δ. The geographic guarantee for freely mobile work is the least over hours of Σ min(bᵢ,rᵢₜ). Buy the equipment first. Nature can choose any compatible history. This worst case assigns no probability to a history.

Every hour supplies at least min(Δ, minᵢ bᵢ). Either all the residual can be used, or at least one site has enough to run its entire installation. And every plan supplies at most Δ at the regional peak. The key question is whether one place could be left with **all** Δ, no matter which place we choose. If so the guarantee cannot exceed that place's installed capacity. With total budget B in physical GW, the highest guarantee is

```text
min(Δ, B / number of places).
```

Equal placement attains it for these measurements. A proportional allocation puts the fewest machines at the smallest site. An equal allocation is an insurance decision. It need not maximize realized output.

| Which place has all 7.57 GW at the common peak? | Proportional to local peaks | Equal allocation | 7.57 GW installed at every place |
|---|---:|---:|---:|
| Jiangsu | 7.353 | 4.2857 | 7.570 |
| Zhejiang | 6.167 | 4.2857 | 7.570 |
| Anhui | 3.177 | 4.2857 | 7.570 |
| Fujian | 2.7165 | 4.2857 | 7.570 |
| Shanghai | 2.015 | 4.2857 | 7.570 |
| Residual split equally | 7.570 | 7.570 | 7.570 |

[Six synthetic histories](east.py) attain those minima. Use one common peak hour allocating residual as specified. Give each place its own additional peak hour while the others are at 70% of their highs. Fill the other 8,778 hours at a constant load per place chosen to hit each annual total. The exact rational checks verify 8,784 hours, all annual totals, nonnegative demand, all five individual peaks and the common peak. The deliberately simple histories need not resemble actual weather. They show why the summaries alone cannot answer the question.

The first two plans each install 21.4285 GW. Buying the full guarantee consumes 37.85 GW, exactly five copies of 7.57 GW under the allowed histories. Free software with perfect migration cannot move an installed processor to the place with electricity. If machines too were free, we could buy all five copies but still hit the 7.57 GW constraint. Increasing delivered jobs per kWh can change that constraint in job units.

## What is proved

[Coincident.lean](../../proofs/ResearchLab/Economics/Coincident.lean) reuses [MarketOverlap](../../proofs/ResearchLab/Economics/MarketOverlap.lean). Theorems `floor` and `ceiling` give the physical bounds. Under the concentration condition `per_site` and `capital` give necessary investment, `equal` attains the common bound and `optimal` proves the maximum for any finite nonempty set. [EasternPower.lean](../../proofs/Studies/EasternPower.lean) checks `inconsistency`, `guarantee`, `budget`, `small_site`, `all_slack` and `choices`. The application assumes compatible histories and costs linear and identical per physical unit across sites. Python checks that the stated summaries admit the constructed examples. Lean does not establish historical comparability.

A decisive observation would pair provincial demand at the same regional peak with a common interval, common reporting boundary and connection limits net of operating reserves. Even a bound excluding concentration in Shanghai can improve the worst guarantee for proportional placement. Workloads locked to a single site change the problem entirely. See [common checks](power.md#checks) and the [US timing comparison](carry.md).
