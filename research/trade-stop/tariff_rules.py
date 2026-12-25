"""US self-contained tariff lines. Condition on reconciliation with the HS total."""


def classify(first, second, final):
    def judge(x, check):
        return "open" if x is None else ("pass" if check(x) else "fail")

    return {
        "composition": judge(first, lambda n: 10 * n > 9 * 2_188_240),
        "reversal": judge(second, lambda n: n < 0),
        "concentration": judge(final, lambda pair: pair[1] > 0 and 5 * pair[0] >= 4 * pair[1]),
    }
