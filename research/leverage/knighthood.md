# Did a medieval knight have a monopoly on force?

**The knights of Bury St Edmunds had no monopoly over a royal call for service.** They disputed an obligation to serve overseas. Their abbot found four replacements and the king told them where to serve.

Did only knights have a lawful duty to bear arms? Could the local knights block a call by refusing it? One exception defeats each claim. Neither test measures who usually won or how safe the town was.

## Who could say no?

[Henry II's Assize of Arms (1181), §§1–4, 7, 9–10 and 12](https://constitution.org/1-History/sech/sech_034.htm) already imposed duties on townsmen and other free men by status and wealth. The oath bound them to royal command. Royal justices supervised it. There were exclusions, including restrictions on Jews. This is a rule about lawful participation. It cannot tell us who turned up at Bury.

For actual disputes, take the abbey's lands and tenants in eastern England around 1194–1202. Our witness is Jocelin, a monk at Bury.

| Dispute | Who could act and who could answer back? |
|---|---|
| [Dues, c. 1196–98, pp. 96–100](https://www.gutenberg.org/files/37780/37780-h/37780-h.htm#page_96) | The knights delayed by insisting their peers be present. Hubert, the royal justiciar, required each to answer for his own holding. Abbot Samson sold Alberic de Vere's cattle to make him appear. The abbey had a court, but the settlements needed recognition in the king's court. |
| [Overseas service, 1197–98, pp. 128–30](https://www.gutenberg.org/files/37780/37780-h/37780-h.htm#page_128) | Richard I demanded mounted service. Samson summoned his tenants, who denied owing it abroad. Samson feared losing his lands. Richard initially declined cash, then accepted **four hired knights for four places**. Samson advanced **36 marks** for **40 days**. |
| [Lakenheath market, 1201–02, pp. 203–06](https://www.gutenberg.org/files/37780/37780-h/37780-h.htm#page_203) | The abbey held local jurisdiction in the Liberty of St Edmund. The sheriff passed King John's order against a rival market to Samson. A demand failed. Samson called out the abbey's men through his bailiffs. They seized property. The bishop of Ely complained. A royal writ summoned Samson to the Exchequer and ordered livestock returned pending review. Compliance is unknown. |

The advance covered **160 person-days**, averaging nine marks per man in expenses. **£100 went separately to Richard** to end the obligation after day 40. A royal writ allowed recovery against the tenants' holdings. They pleaded hardship and Samson accepted two marks per fee. [Jane's translation](https://sourcebooks.fordham.edu/basis/jocelin.asp) gives the terms under 1198. We lack receipts, days actually served and evidence of who disciplined these four on duty.

A knight's fee was a unit of landholding and obligation. [Antonia Gransden's chapter 8 summary](https://www.cambridge.org/core/books/abs/history-of-the-abbey-of-bury-st-edmunds-11821256/samson-and-the-knights-of-st-edmund/9EBA9C3B9CD880B2C36772BD87A35D27) gives a service quota of 40 in 1166. The [updated 1200 list, pp. 183–85](https://www.gutenberg.org/files/37780/37780-h/37780-h.htm#page_183) sums to **52¾ fees in 37 entries**, including joint and fractional holdings. We cannot use that later total to count men or receipts.

[The Lakenheath entry by Samantha Letters](https://archives.history.ac.uk/gazetteer/suff.html#Lak) independently traces Ely's grant on 25 March 1201 and a 1202 jury finding of harm to Bury's market. The account of the seizure comes from Bury itself.

## When a knight did command

[William Marshal commanded men at Arques in Normandy in 1202–03](https://doi.org/10.1093/hisres/htab010). He held that responsibility in John's service. A Norman Exchequer account records payments to knights and serjeants (Nick Hopkinson, p. 220, notes 42–46). His command came with an assignment and a payroll.

At Bury, [knights ignored Samson's ban on a tournament](https://www.gutenberg.org/files/37780/37780-h/37780-h.htm#page_83). On a separate occasion young nobles and followers forced their way out of town. Samson excommunicated the offenders after consulting Hubert. Many later sought absolution. Losing control that day still left Samson able to discipline them.

**The substitutes were themselves knights.** The need for mounted skill persisted while the ability to hire shifted control toward the abbot and king. A record showing the hires required the objecting tenants' consent would overturn that reading. Without willing substitutes, the same technology could leave those tenants decisive. In the dues dispute, royal procedure also strengthened a local lord by breaking collective delay.

Cheaper tools might let more people act alone or let one paymaster replace holdouts more easily. Compare refusals, accepted replacements and orders reversed on review before and after a price fall, against districts without the change. Track injuries per resident-year independently. **These disputes cannot tell us whether violence rose.**

## Replay

From the repository root with the locked environment, run the public check first.

```sh
export PYTHONPATH=. UV_OFFLINE=1
uv run --locked --offline python research/leverage/knighthood.py
uv run --locked --offline python -m pytest -q research/leverage/test_knighthood.py
uv run --locked --offline python research/leverage/knighthood.py --root .local
```

The [seven records](knighthood.json) are exploratory. [Six saved files and the local search log](knighthood-files.json) cover five works. Six abstract searches gave no hits. The two translations share one witness. Hopkinson dates the call to 1197–98 (p. 217, n. 28). The [saved transcription](https://www.readkong.com/page/ultra-mare-in-servicio-domini-regis-english-barons-and-the-1741868) covers both cited pages. The [private check](knighthood.py) verifies bytes and passages in `.local/knighthood/v1/`, reads six terms and recounts the list in quarters, excluding itemized breakdowns. Interpretation remains manual. [Tests](test_knighthood.py) · [Dependencies](../../frontier/lineage/knighthood.json).

[Release collective-v1](../../releases/collective-v1.json) pins the code and inputs. Run `just replay collective-v1 knighthood`, `just replay collective-v1 collective-data` and `just replay collective-v1 knowledge`.
