# Transfer the mine warning to different outputs

**Prediction.** The prior-conflict adjustment trained on metals lowers squared error in both a fuel panel and a second ore panel without refitting.

The [first historical test](declines-protocol.md) showed a very small improvement for 14 mine products. We know its full results and warning signs, including the future-label check. From BGS we have inspected 2024 coverage, table titles, commodity identifiers and units for other products. We have not computed changes, fitted any models or joined the new panels to conflict records. This reuses country-years and the same archive. It tests transfer to other outputs, not independence or real-time feasibility.

## Held quantities and rules

1. Preserve the original two models and both years of production history needed for the prior-drop flag. Use exactly the same mappings and missing-data rules. Reuse the 1991–2014 fits on the original 14 metals without updates. Evaluate only 2015–2024 as before.
2. From BGS Production use exact English table titles beginning “Production of ” and ending with one of the following names. One stratum covers crude petroleum and natural gas. The other covers bauxite, chromium ores and concentrates, iron ore and manganese ore. Each had one commodity code in the 2024 inspection. No mixing tonnes and cubic metres. The equally weighted binary events are comparable on a proportional-change definition alone.
3. Apply the same minimum support rule within each panel. Pass only if both have support and strictly lower augmented error. Fail if any panel with support has equal or higher augmented error. Otherwise leave open. Report per-panel missing-outcome bounds. Report a refit to each domain’s own 1991–2014 rows separately.
4. Describe changes after substituting explicit UCDP codes for Vietnam, Yemen and post-union Serbia in the country mapping, after accounting for repeated national observations, and when using counts of multiple armed opponents. Keep all of those checks separate from the primary test.

No specific group, causal mechanism, event, firm, route or policy choice is identified. The test concerns national annual totals.
