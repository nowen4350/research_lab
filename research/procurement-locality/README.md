# Is purchased work performed near the recipient?

[FY2026 transfer test](holdout.md). Replay with both August 2026 contract archives.

**In one narrow slice of federal purchasing, yes.** Among 5,713 comparable FY2025 awards, 47.2% have the same recipient and performance state. Shuffling performance places among awards with the same funding agency and product code gives 10.8%. The slice covers contracts awarded by Defense with funding agency code other than 097. It cannot represent civilian purchasing as a whole.

This is exploratory. No protocol was committed before scoring, and the slice was chosen because the local cache had no archive awarded by civilian agencies.

See the [transfer experiment](transfer.md) for the harder question of predicting locality for previously unseen recipients.

## Result

| Measure | Awards | Observed | Shuffled mean | Shuffled 95% range |
| --- | ---: | ---: | ---: | ---: |
| Same state | 5,713 | 47.2% | 10.8% | 10.1–11.4% |
| Same five-digit ZIP | 5,713 | 14.3% | 1.9% | 1.6–2.2% |
| Median distance | 5,562 | 260 km | 1,126 km | 1,101–1,148 km |

Each one-sided p value is 0.005, the smallest that 199 shuffles can give. Counting each distinct combination of purchase group, recipient and places once leaves 4,578 rows, with 51.3% in the same state against 10.9% shuffled. Repeated awards to the same recipient do not explain the gap. [Full aggregates](results.json).

Awards count equally. Dollars are used only to remove awards whose net FY2025 obligation is zero or negative.

## Population

The archive has 4,489,792 actions. The filter keeps 14,747 actions on 9,378 awards. It then drops 3,352 awards without a positive net obligation and 39 with either place outside the US, leaving 5,987. Another 274 are alone in their purchase group, so a shuffle cannot change them. Every remaining award has both states and both ZIPs. For distance, 151 awards have a ZIP that does not match a Census area.

An independent CSV parse of all five archive members also found 14,747 matching actions and no blank funding agency codes.

## Limits

- **Coverage.** No archive awarded by civilian agencies is available offline. Assistance archives cover grants and loans. The missing inputs are the FY2025 contract archives for the civilian awarding agencies.
- **Version.** This uses the August 2026 archive. The repository's `contracts-v1` lock pins a December 2026 release, which is absent locally and whose table omits state and ZIP. The numbers have not been checked against that release.
- **Meaning.** Recipient geography is a reported business address. Performance geography is a reported principal place. Neither shows where goods were made or money was spent. If some entries default to the recipient's address, the gap would be inflated. Same-ZIP awards show how much could be exposed to this.
- **Mechanism.** The shuffle holds funding agency and product code fixed. It does not hold buying office, regional demand or set-aside rules fixed. The gap describes geography and does not establish a preference for local firms.
- **Distance.** ZIPs are matched to 2023 Census area points. They are approximations, and distance is a straight line.

Outputs contain national aggregates only. They have no recipient, award, agency, state or ZIP values.

## Synthetic check

The [invented cases](synthetic.json) have two regional purchase groups. With no added locality, the within-group shuffle gives p = 0.745 for same state and 0.205 for distance. A pooled shuffle wrongly reports locality at p = 0.005 because it mixes the regions. With 20% of awards moved to the recipient's ZIP, the within-group shuffle detects both effects at p = 0.005. This is one seed per case, so it checks the code and does not estimate error rates.

## Replay

Use the repository's Python environment. The fast check needs no downloaded data:

```sh
python -m pytest -q research/procurement-locality
python research/procurement-locality/locality.py
```

The full run takes about 30 seconds and also needs `unzip`. It streams the ZIP, opens the Census database read-only and writes nothing to disk:

```sh
python research/procurement-locality/locality.py --archive "$ARCHIVE" --census "$CENSUS"
```

| Input | Version | SHA-256 |
| --- | --- | --- |
| `ARCHIVE` | [USAspending](https://www.usaspending.gov/download_center/award_data_archive) `FY2025_097_Contracts_Full_20260806.zip` | `f8b8bb48e7d4652fe271dc39c25352ec058a694a985633f4d76c9b3c830a81d9` |
| `CENSUS` | `data.duckdb` built from [us-v1](../../data/collections/us-v1.json), using the 2023 Gazetteer | Source digest in the lock |

Next, test civilian awarding agency archives with a separately defined funding filter. Then repeat it within buying office and region to test whether the gap persists.
