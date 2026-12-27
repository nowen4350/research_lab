# How much trust should we put in a straight line through September ice?

**Give this model no forecasting weight yet.** On a related five-year prediction, both September **area** trends lost to assigning 50% every time. The long trend calls a first month below one million km² by 2050 about a 22% event under independent residuals. Starting in 2007 produces less than 0.001%. This disagreement is a failure of identification. An average of the two would hide it.

## Two measurable events

Use the [NSIDC Sea Ice Index v4](https://nsidc.org/data/g02135/versions/4), [September file](https://noaadata.apps.nsidc.org/NOAA/G02135/north/monthly/data/N_09_extent_v4.0.csv) as retrieved 27 December 2026. The primary event is at least one Northern Hemisphere **monthly September average area strictly below 1.00 million km²** in 2027 through the stated year, comparing the printed column at its published precision. Score extent separately. Neither event is a single ice-free day, a shipping season, or a completely ice-free Arctic.

[User guide, PDF pp.17–18](https://nsidc.org/sites/default/files/documents/user-guide/g02135-v004-userguide.pdf#page=17) counts the full cell above the concentration threshold for extent and weights by concentration for area. The 15% cutoff and treatment of the unsensed polar region matter. Extent includes that region, area excludes it. The source can revise recent values. Lock the input vintage before checking outcomes. Keep missing observations unresolved. Treat a changed method as a break requiring a parallel calculation.

In 48 Septembers, 1979–2026, the smallest reported area was 2.41 and extent 3.57. The 2026 readings were 3.12 and 4.81. The last two records use a different source identifier. These v4 figures can differ from figures in earlier publications.

## How likely under these assumptions

Fit an intercept and a calendar slope by ordinary least squares. Hold that line and its residual standard deviation fixed going forward. Approximate a year's probability p by the lower normal tail at 1.00 for its fitted mean and that standard deviation. This allows unphysical negative latent values, all counted below threshold. There is no carbon path, thickness, physical feedback, parameter uncertainty or structural break in this calculation.

The probability of any crossing is at least the largest annual p and at most the smaller of one and their sum. An annual event is contained in their union and the union counts each outcome at most once. Independent errors give one minus the product of annual survival chances. This last choice is optional. The bounds depend just as strongly on the marginal model.

| September series and fit | Slope, thousand km²/year | By 2030 | By 2035 | By 2040 | By 2050 |
|---|---:|---:|---:|---:|---:|
| Area from 1979 | −46.9 | 0.047% | 0.35% | 1.77% | 22.28% |
| Area from 2007 | −10.2 | <0.001% | <0.001% | <0.001% | <0.001% |
| Extent from 1979 | −74.1 | <0.001% | <0.001% | 0.010% | 1.66% |
| Extent from 2007 | −3.4 | <0.001% | <0.001% | <0.001% | <0.001% |

These are independent-year **model outputs**. Even keeping the long area trend, changing dependence permits **5.09–24.83%** by 2050. The short window begins near a low year. Extrapolating it for 24 more years is especially fragile. See the [outside estimates](oceans.md) before interpreting any of these values.

## A test that can fail sooner

The one-million event has no positive case in the training history. Instead, at the last September of 2001, 2006, 2011, 2016 and 2021, use the data through that month. Ask if at least one of the following five Septembers would fall **more than 0.50 million km² below the previous five-year average**. Compare the mean squared probability error, or Brier score. Zero is perfect. The constant 50% answer scores 0.25. The five outcome periods do not overlap. Their histories do. We use revised data and chose the test after seeing the history. It is a retrospective check, far too small for calibration of a rare event.

| Series | Yes / five | Full trend | Trailing 20 years |
|---|---:|---:|---:|
| Area | 2 | 0.457 | 0.381 |
| Extent | 4 | 0.322 | 0.219 |

The 2027–31 area test is **below 2.582** at least once. The long model gives 87.65% and the short one 35.29%. For extent below 4.138 the pair is 99.69% and 52.58%. Score these unchanged exploratory predictions separately when the five observations are available. For each event use the squared difference from 1 for a breach, 0 for none. Do not retrospectively tune the windows. Seek a physical forcing model with better performance against this proxy and other data before assigning a working probability.

## Replay

`just verify-iceclock` recomputes the [results](iceclock.json) from sufficient statistics and checks 625 regressions including degenerate inputs plus 330 finite joint cases in [tests](test_iceclock.py). `just verify-iceclock-data .local` checks [both inputs](iceclock-files.json) in `.local/iceclock/v1/`, reads all 48 rows and regenerates the origins and events. [Code](iceclock.py). Stored moments are count, sum, sum of squares and sum of zero-based year index times reading, with readings in hundredths of a million km².

27 December 2026, `lab-papers --json search '"Sea Ice Index" "Arctic" "forecast"' --scope abstract --source both --order newest --limit 5` returned zero hits. Same query settings for `"ice-free Arctic" "September"` returned seven, including [PMID 37280196](https://pubmed.ncbi.nlm.nih.gov/37280196/). PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`, no year filter. The calculation uses the measurement product directly.

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 iceclock`, `just replay race-v1 iceclock-data` and `just replay race-v1 knowledge`.
