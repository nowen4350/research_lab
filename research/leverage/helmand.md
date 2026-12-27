# How many sources explain recruitment in Helmand?

One observation can enter the graph twice. The Helmand box in [US Joint Publication 3-24, 22 November 2013, PDF p.33](https://www.walterdorn.net/pdf/US-Joint_COIN_jp3_24_22Nov2013.pdf#page=33) credits Stuart Gordon. The passage from *motivating factors* through *foreign forces* matches **105 consecutive normalized words** in [his field report, PDF p.8](https://gisf.ngo/wp-content/uploads/2014/09/0177-Gordon-2011-Winning-hearts-and-minds-Helmand.pdf#page=8). The doctrine is evidence that the account entered US military teaching. Count the account once when assessing motives.

## What changed

The field report attributes this list to respondents in the preceding words. The box omits that lead-in. It retains the citation. Neither the overlap nor the attribution establishes prevalence. The [body of the study, printed p.47](https://gisf.ngo/wp-content/uploads/2014/09/0177-Gordon-2011-Winning-hearts-and-minds-Helmand.pdf#page=51) describes initial reluctance to speak in groups and later private discussions. The study examined British aid and stabilization in one province during 2006–08. Who could speak and how they were asked both matter.

Local accounts describe protection, kinship obligations, status, disputes over land, religious grievances and resentment of authorities and foreign forces. Poverty could make someone vulnerable. A lack of recourse could mean there was no way to get a grievance heard. Neither observation identifies what an extra month of cash would do. A person who fears retaliation for staying out may have **no safe option**.

That changes the [worker model](outside.md). Put a risk of harm on abstention and compare the expected payoffs of two risky acts. Hold available funds separate. Measure security and access to a trusted forum before asking about the choice. Recheck private answers against independently observed behavior. The field interviews cannot supply a national Taliban recruitment rate, and the model has no estimate of the effect of cash. See the [doctrine review](afghandoctrine.md) and [tests of economic explanations](afghanchoices.md) for separate comparisons.

## Replay

`just verify-helmand` checks the saved [comparison](helmand.json) and boundary tests. `just verify-helmand-data .local` reads the [two pinned PDFs](helmand-files.json) under `.local/helmand/v1/`. The [script](helmand.py) lowercases and keeps sequences of ASCII letters, checks the start and end on each selected page, compares the span and fingerprints it. The attribution flags concern the four words immediately before the span, not bibliographic credit. Check [tests](test_helmand.py) for ambiguous boundaries. The [current Joint Staff copy](https://www.jcs.mil/Portals/36/Documents/Doctrine/pubs/jp3_24.pdf#page=41) was inaccessible for archiving. This replay uses the dated 2013 edition only.

Search on 27 December 2026 used `lab-papers --json search '"Helmand" "Taliban" "recruitment"' --scope abstract --source both --order newest --limit 5`, no year filter, PubMed `full-pubmed26n1767-e21942ab6af869c6` and arXiv `reading-04566c8439fd6f69`. Zero hits. The broader pair Afghanistan and insurgency yielded 22, with no matching field comparison in the newest five. The doctrine's own source credit supplied the lead.

[Release race-v1](../../releases/race-v1.json) pins the code and inputs. Run `just replay race-v1 helmand`, `just replay race-v1 helmand-data` and `just replay race-v1 knowledge`.
