"""Read selected TIDA-050053 records, intersect copper and solve a local dielectric mesh.

Only used by the archived replay. Distances are mm, edge coefficients fF.
"""

import re
import struct
from collections import defaultdict
from io import BytesIO
from zipfile import ZipFile

import numpy as np
import olefile
import shapely as sh
from scipy import sparse
from scipy.sparse.linalg import cg
from shapely.geometry import LineString, Point, Polygon, box

UNIT = 2.54e-6  # 1/10000 mil
EXTENSION = box(53.25, 77.45, 59.10, 81)
TOP, BOTTOM, BOTH = 1, 32, 74


def records(doc, group, tag=None):
    """This revision's length-prefixed streams. Check tags, counts and total length."""
    f = BytesIO(doc.openstream(group + "6/Data").read())
    count = int.from_bytes(doc.openstream(group + "6/Header").read(), "little")
    for _ in range(count):
        if tag is not None and f.read(1) != bytes([tag]):
            raise ValueError(f"Wrong record in {group}")
        parts = []
        for _ in range(6 if group == "Pads" else 1):
            size = struct.unpack("<I", f.read(4))[0]
            part = f.read(size)
            if len(part) != size:
                raise ValueError(f"Short record in {group}")
            parts.append(part)
        if group == "Pads":
            yield parts[0][1:].decode(), parts[4]
        elif tag is not None:
            yield parts[0]
        else:
            yield dict(
                t.split("=", 1)
                for t in parts[0].decode("latin1").rstrip(chr(0)).split("|")
                if "=" in t
            )
    if f.read():
        raise ValueError(f"Unread {group} data")


def region(v):
    # Cached fill ring followed by hole rings. Polygon association is at byte 5.
    start = 22 + struct.unpack_from("<I", v, 18)[0]
    if b"|KIND=0|" not in v[22:start]:
        raise ValueError("Expected cached copper")
    rings = []
    for _ in range(v[14] + 1):
        n = struct.unpack_from("<I", v, start)[0]
        stop = start + 4 + 16 * n
        rings.append(
            [(x * UNIT, y * UNIT) for x, y in struct.iter_unpack("<dd", v[start + 4 : stop])]
        )
        start = stop
    if start != len(v):
        raise ValueError("Region has extra vertices")
    p = Polygon(rings[0], rings[1:])
    if not p.is_valid:
        # One self-touch far above the modeled window. Keep polygonal faces only.
        fixed = sh.union_all([s for s in sh.get_parts(sh.make_valid(p)) if s.area > 0])
        if abs(p.area - fixed.area) > 1e-6 or not fixed.is_valid:
            raise ValueError("Unresolved polygon topology")
        return fixed
    return p


def land(x, y, v):
    w, h = np.array(struct.unpack_from("<ii", v, 21)) * UNIT
    angle = struct.unpack_from("<d", v, 52)[0]
    if angle not in (0, 90, 180, 270):
        raise ValueError("Unrecognized pad angle")
    if angle in (90, 270):
        w, h = h, w
    if v[49] == 2:
        return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    if v[49] != 1:
        raise ValueError("Only round, oval and rectangular pads expected")
    r = min(w, h) / 2
    a, b = w / 2 - r, h / 2 - r
    return (
        LineString([(x - a, y - b), (x + a, y + b)]).buffer(r) if a + b else Point(x, y).buffer(r)
    )


def plot_check(layout, pins, pours):
    """Register PDF form coordinates to the native centers of C7.1 and L1.2."""
    from pypdf import PdfReader
    from scipy.spatial import cKDTree

    pages = PdfReader(layout).pages

    def vertices(page):
        body = pages[page - 1]["/Resources"]["/XObject"]["/IF0"].get_data()
        xy = np.array(re.findall(rb"([0-9.]+) ([0-9.]+) [ml]\s", body), float)
        return cKDTree((xy - anchor) * scale + native[0])

    # Centers in the top plot before the form's page transform.
    anchor = np.array([(113.4878 + 119.2108) / 2, (260.1995 + 264.1279) / 2])
    pivot = np.array([(166.4203 + 185.7362) / 2, (206.8341 + 217.1922) / 2])
    native = np.array([pins[key][1].centroid.coords[0] for key in ("C7.1", "L1.2")])
    scale = (native[1] - native[0]) / (pivot - anchor)
    out = {}
    for page, layer, net, key in [
        (3, TOP, "SW", "sw"),
        (3, TOP, "FB", "fb"),
        (4, BOTTOM, "-Vo", "ref"),
        (4, BOTTOM, "GND", "system"),
    ]:
        tree = vertices(page)
        xy = sh.get_coordinates(pours[layer, net])
        x, y = xy.T
        local = np.unique(xy[(x > 44) & (x < 64) & (y > 72) & (y < 92)], axis=0)
        errors = tree.query(local)[0]
        if len(local) == 0 or errors.max() >= 0.01:
            raise ValueError("Layer plot disagreement")
        out[key] = dict(
            points=len(local), max_mm=float(errors.max()), matched=int(sum(errors < 0.01))
        )
    return out


def read_geometry(path, layout):
    with ZipFile(path) as z:
        data = z.read("5_TIDA050053-CAD-Files/TIDA-050053.PcbDoc")
    with olefile.OleFileIO(BytesIO(data)) as doc:
        board = next(records(doc, "Board"))
        stack = {k: board["V9_STACK_LAYER4_" + k] for k in ("DIELHEIGHT", "DIELCONST")}
        height = float(stack["DIELHEIGHT"].removesuffix("mil")) * 0.0254
        er = float(stack["DIELCONST"])
        nets = [v["NAME"] for v in records(doc, "Nets")]
        parts = []
        description = {}
        for comp in records(doc, "Components"):
            part = comp.get("SOURCEDESIGNATOR", "")
            parts.append(part)
            if part in ("R2", "R3", "R4"):
                description[part] = comp["SOURCEDESCRIPTION"].split(",")[1].strip()
        if set(description) != {"R2", "R3", "R4"}:
            raise ValueError("Missing feedback component")
        sources = list(records(doc, "Polygons"))
        shapes = defaultdict(list)
        for v in records(doc, "Regions", 11):
            idx = struct.unpack_from("<H", v, 5)[0]
            if v[0] in (TOP, BOTTOM) and idx != 65535:
                src = sources[idx]
                if src["LAYER"] != {TOP: "TOP", BOTTOM: "BOTTOM"}[v[0]]:
                    raise ValueError("Layer mismatch")
                shapes[v[0], nets[int(src["NET"])]].append(region(v))
        regions = {k: list(v) for k, v in shapes.items()}
        pours = {k: sh.union_all(p) for k, p in shapes.items()}
        holes = defaultdict(list)
        pins = {}
        vias = 0
        for name, tag in [("Pads", 2), ("Vias", 3), ("Tracks", 4)]:
            for entry in records(doc, name, tag):
                if name == "Pads":
                    number, v = entry
                else:
                    v = entry
                layer, net, part, xi, yi = struct.unpack_from("<B2xH2xH4xii", v)
                if layer not in (TOP, BOTTOM, BOTH):
                    continue
                if net == 65535:
                    raise ValueError("Unassigned conductor")
                n = nets[net]
                x, y = xi * UNIT, yi * UNIT
                if name == "Pads":
                    p = land(x, y, v)
                    key = parts[part] + "." + number
                    pins[key] = (n, p)
                    bore = struct.unpack_from("<i", v, 45)[0] * UNIT
                elif name == "Vias":
                    dia, drill = struct.unpack_from("<ii", v, 21)
                    p = Point(x, y).buffer(dia * UNIT / 2)
                    bore = drill * UNIT
                    vias += 1
                else:
                    xx, yy, width = struct.unpack_from("<iii", v, 21)
                    p = LineString([(x, y), (xx * UNIT, yy * UNIT)]).buffer(width * UNIT / 2)
                if layer == BOTH:
                    shapes[TOP, n].append(p)
                    shapes[BOTTOM, n].append(p)
                    holes[n].append(Point(x, y).buffer(bore / 2))
                else:
                    shapes[layer, n].append(p)
        if any(
            v[0] in (TOP, BOTTOM)
            for group, tag in [("Fills", 6), ("Arcs", 1)]
            for v in records(doc, group, tag)
        ):
            raise ValueError("Unexpected extra copper")
    copper = {k: sh.union_all(p) for k, p in shapes.items()}
    for k, p in copper.items():
        for j, q in copper.items():
            if k[0] == j[0] and k[1] < j[1] and p.intersection(q).area > 1e-7:
                raise ValueError(f"Conductor collision {k} {j}")
    labels = {
        pin: pins[pin][0]
        for pin in (
            "U1.3",
            "U1.4",
            "U1.5",
            "U1.8",
            "C13.1",
            "C13.2",
            "C9.1",
            "C9.2",
            "L1.1",
            "L1.2",
            "R2.1",
            "R2.2",
            "R3.1",
            "R3.2",
            "R4.1",
            "R4.2",
        )
    }
    ref = copper[BOTTOM, "-Vo"]
    gap = min(
        EXTENSION.distance(p) for (layer, n), p in copper.items() if layer == BOTTOM and n != "-Vo"
    )
    if EXTENSION.intersection(ref).area <= 0 or gap <= 0:
        raise ValueError("Patch must touch only the negative output")
    sw = pours[TOP, "SW"]
    fb = pours[TOP, "FB"]
    stats = dict(
        plots=plot_check(layout, pins, regions),
        divider=description,
        pads=len(pins),
        vias=vias,
        nets=len(nets),
        pad_nets=labels,
        height_mm=height,
        er=er,
        sw_pour_mm2=sw.area,
        sw_to_ref_mm2=sw.intersection(pours[BOTTOM, "-Vo"]).area,
        sw_to_system_mm2=sw.intersection(pours[BOTTOM, "GND"]).area,
        fb_pour_mm2=fb.area,
        fb_to_ref_mm2=fb.intersection(pours[BOTTOM, "-Vo"]).area,
        extension_mm2=EXTENSION.difference(ref).area,
        patch_gap_mm=gap,
        sw_to_extended_mm2=sw.intersection(ref.union(EXTENSION)).area,
        sw_land_union_mm2=copper[TOP, "SW"].area,
        all_sw_to_ref_mm2=copper[TOP, "SW"].intersection(ref).area,
        all_sw_to_extended_mm2=copper[TOP, "SW"].intersection(ref.union(EXTENSION)).area,
        all_sw_to_system_mm2=copper[TOP, "SW"].intersection(copper[BOTTOM, "GND"]).area,
        all_sw_to_system_gap_mm=copper[TOP, "SW"].distance(copper[BOTTOM, "GND"]),
        gap_sw_fb_mm=copper[TOP, "SW"].distance(copper[TOP, "FB"]),
        c13_to_pin4_mm=pins["C13.2"][1].distance(pins["U1.4"][1]),
        c9_to_pin4_mm=pins["C9.2"][1].distance(pins["U1.4"][1]),
    )
    return stats, copper, {k: sh.union_all(p) for k, p in holes.items()}


def laplacian(nx, ny, n, air, step, h, er):
    """Finite-volume capacitance graph. Exterior faces are insulating."""
    eps = 8.85418782  # fF/mm
    dz = h / n
    layers = np.full(n + 2 * air, eps)
    layers[air : air + n] *= er
    # Horizontal edges straddling an interface use two parallel half cells.
    lateral = (np.r_[layers, 0] + np.r_[0, layers]) * dz / 2
    axial = layers * step**2 / dz

    def path(weights):
        main = np.r_[weights, 0] + np.r_[0, weights]
        return sparse.diags([-weights, main, -weights], [-1, 0, 1], format="csr")

    plane = sparse.kronsum(path(np.ones(nx - 1)), path(np.ones(ny - 1)), format="csr")
    return sparse.kron(sparse.diags(lateral), plane, format="csr") + sparse.kron(
        path(axial), sparse.eye(nx * ny), format="csr"
    )


def solve(matrix, fixed, sw):
    free = fixed == 0
    u = (fixed == sw).astype(float)
    block = matrix[free][:, free]
    rhs = -(matrix @ u)[free]
    inv = 1 / block.diagonal()
    pre = sparse.linalg.LinearOperator(block.shape, matvec=lambda v: inv * v)
    u[free], info = cg(block, rhs, rtol=1e-9, atol=0, maxiter=3000, M=pre)
    if info or u.min() < -1e-7 or u.max() > 1 + 1e-7:
        raise ValueError("Mesh solution failed")
    charge = matrix @ u
    counts = np.bincount(fixed, weights=charge)
    if abs(counts[sw] - u @ charge) > 1e-5 or abs(sum(counts[1:])) > 1e-4:
        raise ValueError("Charge or energy balance failed")
    return u, counts


def mesh(geo, n, step, phase=0.0, width=20, padding=2):
    """Two equal drive experiments on one graph. Change only Dirichlet nodes."""
    stats, copper, holes = geo
    size = int(round(width / step))
    xy = (np.arange(size) + 0.5 + phase) * step - width / 2
    x, y = np.meshgrid(54 + xy, 82 + xy)
    air = padding * n
    labels = np.zeros((2 * air + n + 1, size, size), dtype=np.int16)
    ids = {net: i + 1 for i, net in enumerate(sorted({net for _, net in copper}))}
    for (layer, net), shape in copper.items():
        slot = air if layer == BOTTOM else air + n
        labels[slot, sh.contains_xy(shape, x, y)] = ids[net]
    for net, shape in holes.items():
        labels[air : air + n + 1, sh.contains_xy(shape, x, y)] = ids[net]
    mat = laplacian(size, size, n, air, step, stats["height_mm"], stats["er"])
    before = labels.ravel().copy()
    labels[air, sh.contains_xy(EXTENSION, x, y)] = ids["-Vo"]
    after = labels.ravel()
    if not np.all(after[before > 0] == before[before > 0]) or np.array_equal(after, before):
        raise ValueError("Mesh change must add only new clamps")
    u, q = solve(mat, before, ids["SW"])
    v, p = solve(mat, after, ids["SW"])
    delta = v - u
    cross = (mat @ u) @ delta
    change = delta @ (mat @ delta)
    if abs(cross) > 1e-5 or abs(change - p[ids["SW"]] + q[ids["SW"]]) > 1e-5:
        raise ValueError("First variation or energy discrepancy")

    def read(c):
        return dict(
            total_ff=c[ids["SW"]],
            ref_ff=-c[ids["-Vo"]],
            system_ff=-c[ids["GND"]],
            feedback_ff=-c[ids["FB"]],
            vin_ff=-c[ids["VIN"]],
        )

    return dict(
        n=n,
        step_mm=step,
        phase=phase,
        width_mm=width,
        padding=padding,
        nodes=mat.shape[0],
        clamps=int((before != after).sum()),
        base=read(q),
        extended=read(p),
        change_ff=change,
    )


GRIDS = {
    "center": (7, 0.2, 0.0),
    "offset": (7, 0.2, 0.5),
    "wider": (7, 0.2, 0.0, 24, 3),
    "finer": (10, 0.125, 0.0),
}


def validate_discretization():
    """Parallel plates with insulated sides. Eight by six unit cells."""
    a = laplacian(8, 6, 4, 1, 0.25, 1.5, 4.8)
    tags = np.zeros((7, 6, 8), dtype=np.int16)
    tags[1] = 1
    tags[5] = 2
    _, q = solve(a, tags.ravel(), 2)
    expected = 8.85418782 * 4.8 * 8 * 6 * 0.25**2 / 1.5
    if abs(q[2] - expected) > 1e-6:
        raise ValueError("Plate calibration failed")


def run_meshes(path, layout):
    validate_discretization()
    geo = read_geometry(path, layout)
    results = {}
    for k, opts in GRIDS.items():
        m = mesh(geo, *opts)
        print(k, m["nodes"], "nodes", flush=True)
        results[k] = m
    return {"geometry": geo[0], "meshes": results}
