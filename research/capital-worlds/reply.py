"""Selection into a trade dispute when the respondent can react after seeing entry."""

from dataclasses import dataclass
from fractions import Fraction as Q

from ai_trade import CN, INPUTS, US, Market, accounts, gain, hours

from data.evidence import read


@dataclass(frozen=True)
class Outcome:
    flexible_entry: Q
    min_reply: Q
    max_reply: Q
    starts: Q
    reversible_given_start: Q

    def remains(self, reply):
        if not self.min_reply <= reply <= self.max_reply:
            raise ValueError("Reply outside best responses")
        return self.starts * (1 - self.reversible_given_start * reply)


def equilibrium(prior, cost_ratio, buyer, seller, fee=0):
    """Interior prior and startup cost ratio. Hard type enters against any reply."""
    q, c, loss, rent, k = map(Q, (prior, cost_ratio, buyer, seller, fee))
    if not (0 < q < 1 and 0 < c < 1 and loss >= 0 and rent > 0 and k >= 0):
        raise ValueError("Outside the two-type game")
    benefit = q * (loss - k)
    cost = (1 - q) * (rent + k)
    # x times benefit versus cost is the respondent's unnormalized reply gain.
    if benefit < cost:
        return Outcome(Q(1), Q(0), Q(0), Q(1), q)
    x = cost / benefit
    starts = 1 - q + q * x
    reply = 1 - c
    return Outcome(x, 0 if x == 1 else reply, reply, starts, q * x / starts)


def with_fixed_stakes(
    account, initiator, *, low=500, high=300_000, setup=250, prior=Q(1, 2), fee=0
):
    """Keep the net gain from an unopposed cut fixed while changing the two buyer losses."""
    harm = initiator.buyer
    if not (0 < prior < 1 and 0 < setup < low < high and high - harm > setup):
        raise ValueError("Require an always-entering high type and profitable unopposed entry")
    if min(harm, account.buyer, fee) < 0 or account.seller <= 0:
        raise ValueError("Invalid stakes")
    if low == harm:
        raise ValueError("Reversal tie requires a further behavioral assumption")
    if low > harm:
        # Both continue after retaliation. Reply strictly loses seller rent.
        return Outcome(Q(1), Q(0), Q(0), Q(1), Q(0))
    return equilibrium(prior, Q(setup) / Q(low), account.buyer, account.seller, fee)


def cohorts(days, backup_days=None):
    """Replace only bilateral item counts. Keep the two reporters separate."""
    data = read(INPUTS)
    imports = {r[1]: r[2:4] for r in data["imports"] if r[0] == 2025}
    exports = {r[1]: r[2] for r in data["exports"] if r[0] == 2025}
    for label, sources in (("imports", None), ("exports", (CN, US))):
        markets = []
        for i, country in enumerate((US, CN)):
            total, partner = imports[country]
            count = partner if sources is None else exports[sources[i]]
            markets.append(Market(total - partner, count, (90, 30)[i]))
        gains = [gain(hours(days, m.lag), 165) for m in markets]
        backup = (
            [gain(hours(days, m.lag + backup_days), 165) for m in markets]
            if backup_days is not None
            else (0, 0)
        )
        yield label, accounts(markets, gains, 0.25, backup)


def report():
    for days, delay in ((180, None), (180, 30), (1095, 30)):
        for source, pair in cohorts(days, delay):
            for name, a, other in (("US", *pair), ("China", *reversed(pair))):
                print(days, delay, source, name, f"L={a.buyer:.2f} R={a.seller:.2f}", end=" ")
                result = with_fixed_stakes(a, other)
                print(
                    f"threshold={a.response_threshold():.5%}",
                    f"starts={float(result.starts):.5%}",
                    f"reply=[{float(result.min_reply):.1%},{float(result.max_reply):.1%}]",
                    f"reversible={float(result.reversible_given_start):.5%}",
                    f"remains={float(result.remains(result.max_reply)):.5%}",
                )


if __name__ == "__main__":
    report()
