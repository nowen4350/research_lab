"""An illustration of study value that keeps the proxy endpoint and preferences explicit."""

from math import hypot
from statistics import NormalDist

NORMAL = NormalDist()


def study_value(prior_mean, prior_sd, se, burden, observed):
    """Net utility per 1,000 invitations. One unit is one fewer interval diagnosis.

    The alternative is to leave the invitation policy unchanged (utility zero).
    No clinical value for an interval diagnosis, burden or prior is estimated here.
    """
    if min(prior_sd, se) <= 0:
        raise ValueError("Positive uncertainty required")
    gap = prior_mean - burden
    # Before seeing a result, the posterior mean is itself normally distributed.
    spread = prior_sd**2 / hypot(prior_sd, se)
    z = gap / spread
    evsi = spread * NORMAL.pdf(z) + gap * NORMAL.cdf(z) - max(gap, 0)
    post_mean = prior_mean + prior_sd**2 / (prior_sd**2 + se**2) * (observed - prior_mean)
    post_sd = prior_sd * se / hypot(prior_sd, se)
    # Value of switching from the prior choice, evaluated under this posterior.
    margin = post_mean - burden
    realized = max(0, margin) - (margin if gap > 0 else 0)
    return {
        "evsi": max(0, evsi),
        "post_mean": post_mean,
        "post_sd": post_sd,
        "conditional_gain": realized,
        "switch": (margin > 0) != (gap > 0),
    }


if __name__ == "__main__":
    # PMID 31774954 reports a 2.5 (1.0 to 3.7) difference per 1,000.
    for burden in (0.5, 1.5, 2.0, 2.5, 4.0):
        print(burden, study_value(1.5, 1.5, (3.7 - 1.0) / 3.92, burden, 2.5))
