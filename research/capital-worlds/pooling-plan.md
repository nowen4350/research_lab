# Can another survey panel improve a thin estimate?

27 December 2026. Second retrospective check after the [firm plan](firms-plan.md). [Analysis](diffusion.md)

## Information already used

I saw the full three-rule forecast comparison through 202621, the initial and final size gaps in the 19 sectors, all recent manufacturing current-use cells and the published national, industry 31, mixed-unit and A/G size totals and averages. The public file was downloaded and parsed into a private cache including later observations. I did not view or score the last four waves of the other numeric sector-by-size estimates. I know that the instrument changed at 202622. Reserve those four waves, dropping all manufacturing and mixed units. This is a transfer test against existing data. It is neither blind nor prospective.

## Rules

At origins 202609 through 202612 use stated intentions for the next six months and compare with reported use 13 waves later at 202622–25. Require at origin a cell's current use, intention and the standard error on intention. Use only dates up through each origin. Discard unavailable outcomes from scoring after freezing the digest for all qualified forecasts.

Use the last five **preceding** fortnightly panels for a prior mean for the same sector and size (at least three available). Use a stylized normal measurement error at the published standard error, a normal prior with that mean and a fixed standard deviation of 4 percentage points, and squared-error loss. Take the posterior mean for the latent intention. This is a smoothing rule. It ignores prior-mean error and common shocks. The later use rate is a different quantity, so a better intention estimate need not reduce forecast error.

Compare with the origin use, raw intention, prior mean alone and the flat mean of all available intentions including the origin. Also use a different prior based on all other nonmanufacturing numeric sectors of the same size in the origin wave (at least three), with the same 4 point standard deviation. Require all six forecasts on the same rows. Compare mean squared percentage-point error across cells. Report absolute errors too.

## Predictions

1. The temporal posterior strictly beats the raw intention.
2. The temporal posterior strictly beats the flat mean of the available panels.
3. The temporal posterior strictly beats the cross-sector posterior.
4. On the rows where the published intention standard error is at least 5 percentage points the temporal posterior strictly beats the raw intention.

Use no significance test treating the cells as independent. A zero denominator leaves a comparison unscored. Checking selection, other dispersions, maximum damage from incomplete labels and recency are secondary diagnostics.
