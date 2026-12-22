"""IKEA product and part hierarchies from glTF scene headers. Geometry is never downloaded."""

import json
import re
import struct
from urllib.parse import quote
from urllib.request import Request, urlopen

import pyarrow as pa

COMMIT = "2c3f453a7ed7e3a056939ecca6a888ccfaf5695c"
REPO = "IKEA/IKEA3DAssemblyDataset"
RAW = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"
HEADER_LIMIT = 1_000_000
# Folder: article, assembly document, GLB bytes and Git blob in the pinned tree.
PRODUCTS = {
    "BEKVÄM_30178884": (
        "30178884",
        "AA-444158-9",
        43025296,
        "34a918e9b44b08ea5673c5b4123d0cb1a6714807",
    ),
    "BEKVÄM_40463852": (
        "40463852",
        "AA-323406-7",
        48053868,
        "9b0fbb63ac6eedbf14787c0ea8b6f460dc84bd14",
    ),
    "DALFRED_60155602": (
        "60155602",
        "AA-399492-11",
        12800892,
        "efa66a3f7c444e9dfb40df9a988589427a51bb7a",
    ),
    "EKET_00333947_70x35x35": (
        "00333947",
        "AA-1914748-7",
        69369348,
        "1cc5bcefbb3f21422e1567ef1996445940c95191",
    ),
    "EKET_70332124_35x25x35": (
        "70332124",
        "AA-1914763-5",
        15116188,
        "32bc1b46c5b268e731a64f5b89859191245e1923",
    ),
    "LACK_30449908_55x55": (
        "30449908",
        "AA-207276-4",
        3186812,
        "7999b5d95e62c2bc3f8ef554fc7e36d1055fabac",
    ),
}


def groups(source):
    return {
        "assembly-v1": {
            "ikea": source(
                f"https://github.com/{REPO}/tree/{COMMIT}",
                {
                    "products": "regexp_full_match(article, '[0-9]{8}') AND parts>0",
                    "parts": (
                        "length(name)>0 AND (parent IS NULL)=(depth=0) "
                        "AND (depth=0 OR least(size_x_m, size_y_m, size_z_m)>=0)"
                    ),
                    "part_materials": "length(material)>0 AND triangles>0",
                },
                transport="assembly",
                reader="assembly",
                max_bytes=5_000_000,
            )
        }
    }


def read_range(url, start, end, size):
    request = Request(url, headers={"Range": f"bytes={start}-{end}"})
    with urlopen(request, timeout=60) as response:
        if (
            response.status != 206
            or response.headers.get("Content-Range") != f"bytes {start}-{end}/{size}"
        ):
            raise ValueError("Unexpected GLB byte range")
        data = response.read(end - start + 2)
    if len(data) != end - start + 1:
        raise ValueError("Incomplete GLB transfer")
    return data


def header_length(data, size):
    """Length of the JSON chunk that a GLB file must place first."""
    magic, version, total, length, kind = struct.unpack("<4sIII4s", data)
    if (magic, version, total, kind) != (b"glTF", 2, size, b"JSON"):
        raise ValueError("Unexpected GLB header")
    if not 0 < length <= HEADER_LIMIT:
        raise ValueError("Unexpected scene size")
    return length


def download():
    from .fetch import packed

    files = {}
    for name in ("README.md", "LICENSE.md"):
        with urlopen(RAW + name, timeout=60) as response:
            files[name] = response.read(HEADER_LIMIT)
    for product, (_, _, size, _) in PRODUCTS.items():
        url = RAW + quote(f"Dataset/{product}/glTF_glb/{product}.glb")
        length = header_length(read_range(url, 0, 19, size), size)
        files[f"{product}.gltf.json"] = read_range(url, 20, 19 + length, size)
    return packed(files), {"commit": COMMIT}


def scene(product, gltf):
    """Walk one scene tree. Sizes are extents along each part's own axes in metres."""
    nodes, accessors = gltf["nodes"], gltf["accessors"]
    parts, materials, seen = [], [], set()
    stack = [(i, None, 0) for i in reversed(gltf["scenes"][gltf.get("scene", 0)]["nodes"])]
    while stack:
        index, parent, depth = stack.pop()
        node = nodes[index]
        if index in seen or "matrix" in node:
            raise ValueError("Unexpected scene hierarchy")
        if any(abs(s - 1) > 1e-3 for s in node.get("scale", [])):
            raise ValueError("Scaled part needs an explicit size conversion")
        seen.add(index)
        name = node["name"].replace("\u200b", "").strip()
        position = node.get("translation", [0, 0, 0])
        row = dict(
            product=product,
            node=index,
            parent=parent,
            depth=depth,
            name=name,
            # The two or three digit suffix numbers copies in the scene.
            base_name=re.sub(r"_\d{2,3}$", "", name),
            **{f"offset_{a}_m": float(v) for a, v in zip("xyz", position, strict=True)},
            **{f"size_{a}_m": None for a in "xyz"},
        )
        if "mesh" in node:
            triangles, low, high = {}, [], []
            for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
                if primitive.get("mode", 4) != 4:
                    raise ValueError("Expected triangles")
                bounds = accessors[primitive["attributes"]["POSITION"]]
                low.append(bounds["min"])
                high.append(bounds["max"])
                material = gltf["materials"][primitive["material"]]["name"]
                count = accessors[primitive["indices"]]["count"] // 3
                triangles[material] = triangles.get(material, 0) + count
            for i, axis in enumerate("xyz"):
                row[f"size_{axis}_m"] = max(v[i] for v in high) - min(v[i] for v in low)
            materials.extend(
                dict(product=product, node=index, material=m, triangles=n)
                for m, n in triangles.items()
            )
        parts.append(row)
        stack.extend((i, index, depth + 1) for i in reversed(node.get("children", [])))
    if len(seen) != len(nodes):
        raise ValueError("Scene omits nodes")
    return parts, materials


def materialize(db, key, archive, source, scratch):
    products, parts, materials = [], [], []
    for product, (article, document, size, blob) in PRODUCTS.items():
        rows, links = scene(product, json.loads(archive.read(f"{product}.gltf.json")))
        products.append(
            dict(
                product=product,
                article=article,
                assembly_document=document,
                parts=sum(r["depth"] > 0 for r in rows),
                glb_bytes=size,
                glb_git_blob=blob,
            )
        )
        parts.extend(rows)
        materials.extend(links)
    for name, rows in [("products", products), ("parts", parts), ("part_materials", materials)]:
        db.from_arrow(pa.Table.from_pylist(rows)).create(name)
