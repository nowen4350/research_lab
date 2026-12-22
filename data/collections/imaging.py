"""Published case material, annotation metadata, and a bounded DICOM sample."""

import csv
import io
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pyarrow as pa

from . import health_pmc

TCIA = "https://www.cancerimagingarchive.net/wp-content/uploads/"
NBIA = "https://nbia.cancerimagingarchive.net/nbia-api/services/v1/"
NIH = (
    "https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/"
    "e1cf4efdf2b75a8ac7bbed039a90efd04873716b/data/"
)
CASES = (
    "https://huggingface.co/datasets/zou-lab/MedCaseReasoning/resolve/"
    "469a5365bc534b5b2b9cfbc52b2ef2a10f43a339/data/"
)


SERIES = {
    "ct0": "1.3.6.1.4.1.14519.5.2.1.6279.6001.314917368146772872954571551463",
    "ct1": "1.3.6.1.4.1.14519.5.2.1.6279.6001.303494235102183795724852353824",
    "cr0": "1.3.6.1.4.1.14519.5.2.1.6279.6001.273831933125344438720753919980",
    "cr1": "1.3.6.1.4.1.14519.5.2.1.6279.6001.878278599615176577933791423896",
    "cr2": "1.3.6.1.4.1.14519.5.2.1.6279.6001.188446475105780139686282243354",
    "cr3": "1.3.6.1.4.1.14519.5.2.1.6279.6001.133627125705000862622611101933",
    "cr4": "1.3.6.1.4.1.14519.5.2.1.6279.6001.170617690240791331933414174407",
    "cr5": "1.3.6.1.4.1.14519.5.2.1.6279.6001.197571418213646233014868925501",
    "dx0": "1.3.6.1.4.1.14519.5.2.1.6279.6001.493562949900213760403901722902",
    "dx1": "1.3.6.1.4.1.14519.5.2.1.6279.6001.205550812074465829503406596652",
    "dx2": "1.3.6.1.4.1.14519.5.2.1.6279.6001.146550750837219764744267805943",
    "dx3": "1.3.6.1.4.1.14519.5.2.1.6279.6001.134431713337414332708539217972",
    "dx4": "1.3.6.1.4.1.14519.5.2.1.6279.6001.183792477767310422201520794020",
    "dx5": "1.3.6.1.4.1.14519.5.2.1.6279.6001.187709112896708878656939174714",
}


def groups(source):
    return {
        "medcases-v1": {
            split: source(
                CASES + split + "-00000-of-00001.parquet",
                {split: "pmcid IS NOT NULL AND case_prompt IS NOT NULL"},
                split + ".parquet",
                transport="plain",
                reader="imaging",
            )
            for split in ("train", "test", "val")
        },
        "pmc-biliary-v1": {
            "case_reports": source(
                health_pmc.BUCKET + "#case-selection",
                {"articles": "license IN ('CC BY','CC0')", "article_sections": "length(body)>0"},
                transport="pmc",
                reader="pmc",
            )
        },
        "chest-v1": {
            "radiographs": source(
                NIH + "Data_Entry_2017_v2020.csv",
                {"radiographs": '"Image Index" IS NOT NULL'},
                "images.csv",
                transport="plain",
            ),
            "boxes": source(
                NIH + "BBox_List_2017.csv",
                {"boxes": "width>0 AND height>0"},
                "boxes.csv",
                transport="plain",
                reader="imaging",
            ),
        },
        "lidc-v1": {
            "annotations": source(
                TCIA + "LIDC-XML-only.zip",
                {
                    "reports": "series_uid IS NOT NULL",
                    "sessions": "ordinal>0",
                    "marks": "ordinal>0",
                },
                reader="imaging",
            ),
            "series": source(
                TCIA + "LIDC-IDRI_MetaData.csv",
                {"series": '"Series ID" IS NOT NULL'},
                "series.csv",
                transport="plain",
                reader="imaging",
            ),
            "collections": source(
                NBIA + "getCollectionValues",
                {"collections": "Collection IS NOT NULL"},
                "collections.json",
                transport="plain",
                reader="imaging",
            ),
        },
        "lidc-sample-v1": {
            name: source(
                NBIA + "getImage?SeriesInstanceUID=" + uid,
                {name: "rows_px>0 AND cols_px>0"},
                reader="imaging",
            )
            for name, uid in SERIES.items()
        },
    }


def parse_report(data, name):
    root = ET.fromstring(data)
    for element in root.iter():
        element.tag = element.tag.split("}")[-1]
    header = root.find("ResponseHeader")
    uid = next(
        (
            header.findtext(k)
            for k in (
                "CXRSeriesInstanceUid",
                "SeriesInstanceUid",
                "SeriesInstanceUID",
                "CTSeriesInstanceUid",
            )
            if header.findtext(k)
        ),
        None,
    )
    report = dict(document=name, series_uid=uid, task=header.findtext("TaskDescription"))
    sessions, marks = [], []
    for i, node in enumerate(root.findall("readingSession") + root.findall("CXRreadingSession"), 1):
        session = dict(document=name, ordinal=i)
        sessions.append(session)
        for j, mark in enumerate(node, 1):
            if mark.tag in ("servicingRadiologistID", "annotationVersion"):
                continue
            characteristics = {c.tag: c.text for c in mark.findall("characteristics/*")}
            marks.append(
                dict(
                    **session,
                    position=j,
                    kind=mark.tag,
                    mark_id=mark.findtext("noduleID"),
                    characteristics=json.dumps(characteristics),
                    rois=len(mark.findall("roi")),
                )
            )
    return report, sessions, marks


def dicom(archive, uid):
    from pydicom import dcmread

    records = []
    for name in archive.namelist():
        if not name.lower().endswith(".dcm"):
            continue
        with archive.open(name) as stream:
            image = dcmread(stream, stop_before_pixels=True)
        if str(image.SeriesInstanceUID) != uid:
            raise ValueError("Unexpected DICOM series")
        records.append(
            dict(
                member=name,
                series_uid=uid,
                sop_uid=str(image.SOPInstanceUID),
                modality=str(image.Modality),
                rows_px=int(image.Rows),
                cols_px=int(image.Columns),
            )
        )
    if not records or len({r["sop_uid"] for r in records}) != len(records):
        raise ValueError("Empty or duplicate image set")
    return records


def materialize(db, key, archive, source, scratch):
    if key == "annotations":
        reports, sessions, marks = [], [], []
        for name in archive.namelist():
            if name.endswith(".xml"):
                report, reads, findings = parse_report(archive.read(name), name)
                reports.append(report)
                sessions.extend(reads)
                marks.extend(findings)
        for table, rows in (("reports", reports), ("sessions", sessions), ("marks", marks)):
            db.from_arrow(pa.Table.from_pylist(rows)).create(table)
    elif key == "collections":
        db.from_arrow(pa.Table.from_pylist(json.loads(archive.read(source.member)))).create(key)
    elif key == "series":
        with archive.open(source.member) as stream:
            rows = list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")))
        db.from_arrow(pa.Table.from_pylist(rows)).create(key)
    elif key == "boxes":
        rows = csv.reader(archive.read(source.member).decode().splitlines())
        next(rows)
        records = [
            dict(
                image=r[0],
                finding=r[1],
                x=float(r[2]),
                y=float(r[3]),
                width=float(r[4]),
                height=float(r[5]),
            )
            for r in rows
        ]
        db.from_arrow(pa.Table.from_pylist(records)).create(key)
    elif source.member.endswith(".parquet"):
        path = Path(scratch) / source.member
        path.write_bytes(archive.read(source.member))
        db.read_parquet(str(path)).create(key)
    else:
        db.from_arrow(pa.Table.from_pylist(dicom(archive, source.url.split("=")[-1]))).create(key)
