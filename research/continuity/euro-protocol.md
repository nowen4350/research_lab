# Localize the Belgian antimony oxide discrepancy

**Prediction.** The 2025 Eurostat Belgian export series is within 1% of the Belgian UN series, even after requiring exact product scope and reconciling months.

The [annual comparison](mirror-protocol.md) failed and we know the monthly UN series on both sides. We inspected the Eurostat code lists and two 2020 examples to confirm the dimensions and units. We have not inspected 2025 Comext measurements. The two export publications can use the same customs declarations. Agreement would narrow the scope of a possible error, not corroborate the declarations independently.

## Frozen comparison

- Use Eurostat Comext DS-045409, Belgium as reporter, US as partner, flow 2, annual and monthly in 2025. Request product 282580 and 28258000. Multiply QUANTITY_IN_100KG by exactly 100. No price-based conversion. Require the same release date, labels for antimony oxides, a positive annual value and all 12 monthly observations for each product. Leave open if any are missing, marked with a status flag, or not dimensionally comparable.
- Require six- and eight-digit observations to agree within 1 kg at each frequency. Require sums of Eurostat months to match the Eurostat annual total within 1% of the latter. Compare both annual series to Belgian exports to the US in the annual UN file. Compare each summed Eurostat series with the sum of Belgian monthly UN exports. Use the corresponding UN number as denominator. Pass only if **all** these checks meet their thresholds. Fail if coverage passes and any check misses.
- For interpretation, compare each monthly figure, earlier years, Belgian exports to all partners and aggregate exports by current EU members to the US against US imports assigned to the same set of origins. Distinguish last destination, re-export, production and transit. Aggregation can diagnose redirection within the EU but cannot assign a shipment to a particular chain or identify the correct mass. Do not recode the prior trials.
