"""Read national facility GW from the three fixed Cleanview charts and a duration table."""

from fractions import Fraction
from pathlib import Path

from ledger import archive
from pypdf import PdfReader


def bars(image, count, zero, pixels_per_gw):
    """Find the first solid fill on each centerline. Allow half a pixel for antialiasing."""
    values = []
    for i in range(count):
        x = int(162 + 972 * (i + 0.5) / count)
        color = image.getpixel((x, zero - 4))
        if count == 82 and i == 5 and color == (255, 255, 255):  # June 2020, blank
            values.append(Fraction(0))
            continue
        if color not in {(201, 196, 193), (245, 180, 43)}:
            raise ValueError(f"Unexpected fill in bar {i}")
        top = next(y for y in range(260, zero) if image.getpixel((x, y)) == color)
        values.append(Fraction(2 * (zero - top) + 1, 2) / pixels_per_gw)
    return values


def stocks(image):
    """Use printed labels after checking both bar lengths to within 0.1 GW."""
    for y, label in [(475, 58), (608, 30.6)]:
        right = max(x for x in range(66, 983) if image.getpixel((x, y)) == (245, 180, 43))
        if abs((right + 3 - 66) * 70 / 916 - label) > 0.1:
            raise ValueError("Inconsistent stock label")
    return Fraction("30.6"), Fraction(58)


def construction_inputs(root: Path):
    from PIL import Image

    def source(name):
        return archive(root, name, "construction-files.json")

    page = archive(root, "cleanview-q3.html", "outlook-files.json").read_text()
    if not all(key in page for key in ("40b283b6", "77aff72c", "b16b5a79")):
        raise ValueError("Charts missing from the source article")
    definitions = PdfReader(source("cv-2026-11-dictionary.pdf")).pages[0]
    text = " ".join(definitions.extract_text().split())
    if not all(s in text for s in ("Vertical construction", "Fitted out", "including cooling")):
        raise ValueError("Check power and operating status definitions")
    with Image.open(source("cv-2026-q3-month.png")) as im:
        starts = bars(im, 82, 1028, 124)  # January 2020 through October 2026
    with Image.open(source("cv-2026-q3-quarter.png")) as im:
        quarters = bars(im, 15, 952, Fraction(688, 15))
    with Image.open(source("cv-2026-q3-stock.png")) as im:
        prior, latest = stocks(im)

    discrepancies = [
        abs(sum(starts[i : i + 3]) - q) for i, q in zip(range(36, 81, 3), quarters, strict=True)
    ]
    if max(discrepancies) > 0.04 or [round(float(x), 1) for x in quarters[-2:]] != [11.7, 8.4]:
        raise ValueError("Quarterly series disagrees with monthly bars")
    if [round(float(starts[i]), 1) for i in (69, 81)] != [2.4, 4.6]:
        raise ValueError("October labels disagree")
    table = PdfReader(source("feds-2025-109.pdf")).pages[12]
    line = " ".join(table.extract_text().split()).split("Panel B: Large plans")[1]
    if "19.77 9.78 10.00 18.00 35.00 48" not in line:
        raise ValueError("Check the large project duration row in Table 1")
    return starts, prior, latest, 9.78 / 19.77, max(discrepancies)
