"""Optional study figure. Show selected nets in a local window of the converter."""

from pathlib import Path


def main():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shapely as sh
    from pad_field import BOTTOM, EXTENSION, TOP, read_geometry
    from shapely.geometry import box
    from shapely.plotting import plot_polygon

    D = Path(".local/pad-loop/v1")
    stats, c, h = read_geometry(D / "cad.zip", D / "layout.pdf")
    x1, x2, y1, y2 = 44.5, 62.5, 74.7, 89.9
    clip = box(x1, y1, x2, y2)
    fig, axes = plt.subplots(1, 2, figsize=(13, 7.3))
    fig.subplots_adjust(bottom=0.13, top=0.83, left=0.035, right=0.965, wspace=0.065)
    navy = "#142c42"

    teal = "#80cdbd"
    blue = "#a2bfee"
    red = "#a02219"
    fig.text(
        0.034, 0.945, "What sits under the switching node?", fontsize=19, weight="bold", color=navy
    )
    fig.text(
        0.034,
        0.897,
        "TIDA-050053   /   Same top copper in both views. "
        f"The right panel adds {stats['extension_mm2']:.2f} mm² to the lower return.",
        fontsize=11.5,
        color="#355269",
    )
    for j, ax in enumerate(axes):
        ax.set_facecolor("#f1f2ef")

        def shape(p, fc, ec="none", width=0.7, ax=ax, **kw):
            for q in sh.get_parts(p.intersection(clip)):
                if q.area > 0:
                    plot_polygon(
                        q, ax=ax, add_points=False, facecolor=fc, edgecolor=ec, lw=width, **kw
                    )

        shape(c[BOTTOM, "GND"], teal)
        shape(c[BOTTOM, "-Vo"], blue)
        if j:
            shape(EXTENSION.difference(c[BOTTOM, "-Vo"]), blue, "#35539a", 0.5, hatch="///")
        shape(c[TOP, "SW"], "#ffe0cb44", red, 1.8)
        shape(c[TOP, "FB"], "#6f3c81aa", "#683580", 1.3)
        ax.set_aspect("equal")
        ax.set_xlim(x1, x2)
        ax.set_ylim(y1, y2)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#afbac3")
        ax.set_title(
            ("A   Published layout", "B   Modeled extension")[j],
            fontsize=13,
            loc="left",
            color=navy,
            pad=8,
            weight="bold",
        )
        ax.text(60.9, 87.9, "−Vo", color="#1b3969", ha="center", fontsize=11, weight="bold")
        ax.text(46, 76.1, "GND", color="#14503e", ha="center", fontsize=11, weight="bold")
        ax.text(
            55.9,
            79.05,
            "SW",
            ha="center",
            weight="bold",
            fontsize=12,
            color=red,
            bbox=dict(fc="white", alpha=0.92, ec="none", pad=2),
        )
        ax.text(55.9, 86.4, "FB", fontsize=10, weight="bold", color="#57276e")
        for name, pos, label, col in [
            ("C9", (45.8876, 80.0985), (45.8, 82.25), "#14503e"),
            ("C13", (48.2984, 81.4938), (48.1, 84.05), "#1b3969"),
            ("U1.4", (50.1836, 83.3374), (50.2, 85.6), "#1b3969"),
        ]:
            ax.scatter(*pos, s=35, ec="white", fc=col, zorder=5)
            ax.annotate(
                name,
                pos,
                label,
                arrowprops=dict(arrowstyle="-", color=col),
                ha="center",
                fontsize=9,
                color=col,
                weight="bold",
            )
        ax.plot([59, 61], [75.9, 75.9], c=navy, lw=2)
        ax.text(60, 75.2, "2 mm", ha="center", fontsize=9, color=navy)
        area = stats[("all_sw_to_ref_mm2", "all_sw_to_extended_mm2")[j]]
        ratio = area / stats["sw_land_union_mm2"]
        ax.text(
            0,
            -0.072,
            f"{area:.2f} mm²   /   {ratio:.0%} overlap",
            transform=ax.transAxes,
            color=navy,
            fontsize=12,
            weight="bold",
        )
    fig.text(
        0.034,
        0.025,
        "Dots mark top return pads. Blue is −Vo, green is system ground. "
        "Overlap measures the red switch copper over blue. Purple is feedback.",
        color=navy,
        fontsize=9.4,
    )
    fig.savefig(D / "copper.png", dpi=157)


if __name__ == "__main__":
    main()
