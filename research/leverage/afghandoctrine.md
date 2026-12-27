# What did US investigators conclude about the Taliban insurgency?

**The Taliban could gain some acceptance as a provider of justice and take power without demonstrating majority consent.** The US Special Inspector General for Afghanistan Reconstruction (SIGAR) found a vulnerable Republic, dependent security forces and a withdrawal that changed what people expected as well as what support remained. The speed of the August 2021 collapse tells us little by itself about which government Afghans preferred.

This is an exploratory comparison of two wartime Army and Marine Corps manuals and three SIGAR reports. The manuals set objectives. The inspector investigated reconstruction and the collapse of two different institutions. These are distinct US voices, with no claim to represent every agency. The test is whether the evidence separates voluntary acceptance from compliance and a change in expectations from an actual loss of capacity.

## What the manuals already understood

The [2006 FM 3-24 / MCWP 3-33.5, ¶¶1-113–115](https://www.tecom.marines.mil/Portals/162/Docs/FM3-24%20COIN.pdf#page=33) made legitimate, effective governance the central objective. It treated consent and coercion as coexisting even under legitimate governments. It allowed for local sources of authority including religion and the ability to restore order. The [2014 revision, p. 1-8](https://www.marines.mil/portals/1/mcwp%203-33.5_part1.pdf#page=18) made both legitimacy and control central and [p. 1-10](https://www.marines.mil/portals/1/mcwp%203-33.5_part1.pdf#page=20) explicitly allowed coercive control without acceptance.

The retrospective shift is in **what counted as evidence of progress**. Washington could fund a court that few residents used or support forces that could function only while the sponsor remained. Both facts matter even if one accepts the manual’s objective.

## Five cases in Marjah

The most revealing observation is where people **did** go. In [SIGAR’s August 2021 lessons, pp. 74–75, notes 411–417](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo159506/pdf/GOVPUB-S-PURL-gpo159506.pdf#page=90), Sibghatullah, who oversaw staffing of local governments, recalled that formal judges heard just **five cases** in the first year after the 2010 change of control in Marjah, Helmand. Yet residents took disputes to the district governor. He recalled no follow-through when the governor referred them to the judiciary and mediator. He cited unfamiliar procedures and slow appeals and discounted intimidation because people still approached the governor.

That is an official’s recollection, with no docket, total disputes, referral count or count of Taliban cases in the passage. The five need not have come through the governor. Nationally, SIGAR said roughly 90% of more than $1 billion in US rule-of-law spending in 2003–15 went toward formal justice. Its separate estimate of 80–90% concerns civil disputes handled informally. **Informal justice includes community institutions.** Neither percentage measures Taliban use. SIGAR judged faster, familiar Taliban procedures could confer some legitimacy among some Afghans, while questioning the fairness of outcomes.

**A test of the witness’s inference.** Assume the referrals were tracked and consider one reported path. A blanket deterrent prevents approaching the governor. Following a referral then requires both tolerable delay and absence of a deterrent specific to that second step. Of eight binary combinations, three fit an approach without follow-through. Delay alone, selective intimidation alone and both give the same observation. These are logical possibilities with no assigned probabilities. Selection matters. Residents too frightened to approach anyone are invisible in the governor’s account.

**Falsifier.** A dated register linking even one of those referrals to subsequent attendance would refute the categorical no-follow-up account. Compare linked referrals with independent accounts of delays and threats, including people who never approached the governor. If follow-up went unrecorded, the three-way comparison loses its premise.

## Why the Republic and its forces fell

| Evidence | What SIGAR concluded | Limit |
|---|---|---|
| [Government collapse, November 2022, highlights](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo220710/pdf/GOVPUB-S-PURL-gpo220710.pdf#page=2) | Centralized authority, predation, corruption and disputed elections weakened the Republic. The Taliban could invoke religion and opposition to foreign occupation. Kabul’s exclusion from US–Taliban talks weakened it further. Ghani relied on a narrow circle and the Taliban resisted compromise. | Weak public confidence in Kabul leaves room for several alternatives. A movement’s claim to authority does not measure its acceptance. |
| [Government, pp. 11](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo220710/pdf/GOVPUB-S-PURL-gpo220710.pdf#page=19) [and 8](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo220710/pdf/GOVPUB-S-PURL-gpo220710.pdf#page=16) | On 29 February 2020 the US and Taliban announced the Doha agreement while Washington and Kabul issued a separate declaration of continued partnership. Afghan national security adviser Hamdullah Mohib recalled surprise at Biden’s 14 April 2021 withdrawal announcement. | Leaders could hear different commitments in the same news. One adviser’s retrospective account cannot date everyone’s change of mind. |
| [Forces collapse, February 2023, highlights and transmittal](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo220547/pdf/GOVPUB-S-PURL-gpo220547.pdf#page=2) | SIGAR traced loss of morale to the withdrawal decision and identified six immediate and eight systemic factors. Troops had even seen the US presence as a check on whether Kabul paid them. Leadership turnover and long dependence on outside support mattered too. | Perceived protection of pay differs from measured arrears. These factor counts describe the inspector’s classification, with no causal weights. |
| [Forces, p. 10](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo220547/pdf/GOVPUB-S-PURL-gpo220547.pdf#page=17) and [p. 38, note 421](https://www.govinfo.gov/content/pkg/GOVPUB-S-PURL-gpo220547/pdf/GOVPUB-S-PURL-gpo220547.pdf#page=45) | Local deals predated Doha. Negotiated surrenders multiplied as Taliban victories accumulated alongside direct attacks. Alizai also described markedly longer repair delays as contractor support disappeared. | Others’ visible decisions could change expectations. Violence, material losses and expectations moved together. Surrender cannot identify consent. |

One way to challenge a **separate expectations effect** is to recover contemporaneous beliefs and dated decisions for comparable groups whose actual support had yet to change. If beliefs shifted only after local losses or interrupted support, that would cut against an independent announcement effect there. Neither the continued-support counterfactual nor the relative contribution of foreign backing for the Taliban is identified here. The reports overlap in institutional sources and retrospective interviews. They cannot supply independent votes on causation or explain why individuals joined.

## Replay

From the repository root with the locked environment. The [record](afghandoctrine.json) separates source roles, dates and missing quantities. The [ledger](afghandoctrine-files.json) records four local library searches, three excluded medical titles, URLs and one-based PDF pages. The archived 2006 text is a [mirror](https://ciehub.info/ref/FM/3-24_2006.pdf#page=33) checked against the USMC passage. The 2014 comparison relies on indexed USMC passages only. The private replay checks four file sizes and digests and 22 page-specific passages. Neither check verifies the underlying testimony.

```sh
PYTHONPATH=. uv run --locked --offline python research/leverage/afghandoctrine.py
PYTHONPATH=. uv run --locked --offline python research/leverage/afghandoctrine.py --root .local
uv run --locked --offline python -m pytest -q research/leverage/test_afghandoctrine.py
uv run --locked --offline ruff check research/leverage/{afghandoctrine,test_afghandoctrine}.py
uv run --locked --offline ruff format --check research/leverage/{afghandoctrine,test_afghandoctrine}.py
```

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 afghandoctrine`, `just replay race-v1 afghandoctrine-data` and `just replay race-v1 knowledge`.
