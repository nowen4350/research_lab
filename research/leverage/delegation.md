# When does a state lose control of force it outsources?

**Ask whose refusal could stop a decision in time.** The US paid Blackwater in Iraq, yet the team followed a contractor who ignored orders. Mali’s president reportedly blocked a mine acquisition for Wagner while the army struggled to influence Wagner’s decisions. Under its successor, Russian officials appear to have gained more say and Malian officers less.

These two disputes were selected for visible changes in authority. Compare one decision at a time. Payment can buy future cooperation while leaving a delegate free to act before review. To establish that a state **lost** control, look for a power it once exercised, a contrary instruction it issued and evidence the delegate went ahead. **Neither record establishes all three for the foreign sponsor.**

## Iraq

| Decision | Who could act | Evidence |
|---|---|---|
| Pay and direct | US State Department | [CBO’s second reply to Berry](https://www.govinfo.gov/content/pkg/CHRG-110hhrg39991/html/CHRG-110hhrg39991.htm) identifies the payer. At the [2 October 2007 hearing](https://www.govinfo.gov/content/pkg/CHRG-110hhrg45219/html/CHRG-110hhrg45219.htm), Blackwater’s CEO attributed direction to the embassy security officer. He said the firm could fine or dismiss staff. |
| Disobey an order | Blackwater shift leader | On 16 September 2007, the team followed its leader when he ignored orders. Iraqi police signalled to stop during the Nisour Square shootings. The [appeals opinion, pp. 4–5 and 74](https://www.govinfo.gov/content/pkg/USCOURTS-caDC-15-03078/pdf/USCOURTS-caDC-15-03078-0.pdf#page=4) leaves the issuer of the ignored orders unnamed in that account. |
| Veto renewal | Iraq, then State | Iraq denied a license. On 29 January 2009 State gave written notice that it planned to let the contract lapse. The [Reuters report, opening six paragraphs](https://www.rferl.org/a/US_Will_Not_Renew_Blackwater_Contract_In_Iraq/1377275.html) left the exit date open. |

**Who could undo punishment?** In 2017 the court upheld US jurisdiction and ordered one retrial and three resentencings. The [DOJ register for 22 December 2020](https://www.justice.gov/pardon/pardons-granted-president-donald-j-trump-2017-2021) shows one life sentence dated 14 August 2019 and three prison terms amended on 5 September. The president [pardoned all four appellants](https://www.justice.gov/usao-dc/page/file/1351441/dl) in December 2020. The shift leader was outside that group. This reversal concerned individual punishment. Neither the license nor the chain of command changed through those pardons.

## Mali

**Control over income.** [The Sentry, April 2026, pp. 3 and 10](https://thesentry.org/wp-content/uploads/2026/04/DoublingDown-TheSentry-April2026.pdf#page=10) describes Mali’s 2021 contract with Wagner and local supervision of payments in 2022. Its [August 2025 investigation, pp. 24, 27 and 31](https://thesentry.org/wp-content/uploads/2025/08/WGN-FAM-Aug2025.pdf#page=24) reports interrupted payments and a presidential veto of a proposed mine acquisition backed by Mali’s defence minister. The authors infer Moscow probably covered most Wagner salaries. The shares remain unverified.

[AP’s account of the June 2023 mutiny](https://ny1.com/nyc/all-boroughs/ap-top-news/2023/07/07/armed-rebellion-by-wagner-chief-prigozhin-underscores-erosion-of-russian-legal-system) records Putin acknowledging Russian funding of Wagner and a deal sparing its leader prosecution despite a public threat of punishment. This leaves both the Mali payroll and punishment for conduct in Mali unresolved.

**Control over decisions.** A [Malian officer interviewed in August 2024, pp. 16–17, notes 155–156](https://thesentry.org/wp-content/uploads/2025/08/WGN-FAM-Aug2025.pdf#page=16) described Wagner bypassing approval and disputed claims that Malian superiors had consented. Wagner announced withdrawal in June 2025. The [follow-up, pp. 2, 9–10, 13 and 16](https://thesentry.org/wp-content/uploads/2026/04/DoublingDown-TheSentry-April2026.pdf#page=9) reports that former personnel signed with Africa Corps, Moscow managed the successor and a higher Russian authority now had to approve some decisions. A Malian officer described less local influence. Reports of abuse continued.

Both Mali reports come from one investigative group. The evidence supports a change in approval rules. An independently verified case where senior command refused permission and the decision held would show that the rule could bind. An override would weaken that interpretation.

## Would cheaper AI increase violence?

Suppose a contractor knows more about its conduct than a distant buyer. If AI cuts administrative costs enough for new buyers to finance coercion while independent review stays scarce, violence could rise. If AI helps hosts verify complaints early enough to enforce a veto, harm could fall. A sponsor that wants violence may use tighter control to increase it.

Compare buyers exposed to a software price cut with similar buyers facing unchanged prices. Record what reviewers knew before each decision and follow all proposed contracts through refusal, withdrawal or acceptance. Track buyers who switch providers after refusal. Counting only approvals can hide displaced harm. Compare changes in independently verified civilian harm per exposed population over equal periods. Neither case measures an AI effect or a violence rate.

## Replay

The [17 dated records](delegation.json) include two contextual observations on Russia. Dates mark events or the identified hearings, interviews and reports. [Source keys](delegation-files.json) are file stems in `.local/delegation/v1/`. [Code](delegation.py) · [Tests](test_delegation.py) · [Dependencies](../../frontier/lineage/delegation.json)

```sh
export UV_OFFLINE=1 PYTHONPATH=.
uv run --locked --offline python research/leverage/delegation.py
uv run --locked --offline python research/leverage/delegation.py --root .local
uv run --locked --offline python -m pytest -q research/leverage/test_delegation.py
```

Run from the repository root. The public check compares dates, scopes and people. The private replay checks nine files, 30 passages and the names in the opinion, pardon notice and four sentence records. Swapping two sentence recipients preserved the public count but failed against the register. Historical judgments are hand coded.

On 27 December 2026, `lab-papers search --source both --scope abstract --order newest --limit 4` found zero records for each of `"Nisour Square"`, `"Blackwater" "Iraq"`, `"Wagner Group" "Africa"` and `"private military" "delegation"` across all years in PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. Those indexes miss legal and investigative records. This comparison is exploratory.

[Release collective-v1](../../releases/collective-v1.json) pins the code and inputs. Run `just replay collective-v1 delegation`, `just replay collective-v1 collective-data` and `just replay collective-v1 knowledge`.
