# When can a tracker afford to skip an unseen reply?

Synthetic decision problem for machines.rare. Start with the [frozen fork](fork-protocol.md), the 32 held settings, reference reuse, original first observations and the fixed purchase rule. Public previous results are known. This extension has no subjects or device data.

## New observation family

For a paid observation the ordinary observation law remains in force except for a rare interrupt, independent of branch and first reading. Half of interrupts produce an explicit unresolved response. Half produce a verified branch label. These are synthetic channel symbols, including when the ordinary observation would have been blank. The full policy takes the original measurement, uses its frozen ordinary response map and honors both new symbols. Original stops remain stops. Before any calibration, define the fallback as the original response to a blank follow-up. The tracker is not given the interrupt probability.

Evaluate separate calibration settings with interrupt probabilities 0.001, 0.005, 0.015 and 0.03. For each, use 64, 512, 640 and 2,048 independent follow-ups **per first-reading context that calls for a purchase**. Calibration is stratified, drawing branches from their conditional law given the initial reading. It can cost much more than a stream of unselected trials. Within each calibration setting generate 2,000 independent panels. Use the exact probability of no observed difference from the fallback to simulate the sufficient statistic. Do not simulate trajectories unnecessarily. Seal decisions before evaluating future replies.

## Policies and test

- Full keeps all purchases.
- Empirical skips when all calibration replies produced the fallback action.
- Bounded also requires the one-sided upper bound on the chance of a different action to be at most 1%. With zero changes in n trials the bound is 1 − (0.05/K)^(1/n) for K paid contexts within that layout and prior setting. Otherwise retain the full policy. For K=0 nothing can fail. This uses a union bound over contexts in one setting, without a claim across settings or budgets.

Compare against full follow-up under the same law, then with the deployment interrupt rate changed to 0.05. Count a failed guarantee whenever **any** skipped context has actual conditional action-change probability over 1%. Calculate that probability over calibrations analytically using independent strata. Also report observed frequency per setting from the sealed decisions. Compare mean time saved, wrong-label and unresolved rate changes per original trial, averaging settings equally. Include situations where a shortcut improves either rate. Integrate over future replies exactly. No deployment samples are involved.

Success requires a maximum analytical failure probability at most 5% in every unchanged setting for the bounded rule and a positive time saving in at least one unchanged setting. State precisely where this fails after shift. This guarantee limits disagreement with a fixed rule. It does not imply that the reference decisions were correct.
