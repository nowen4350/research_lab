"""Legal entities, reported relationships and reporting exceptions at a single cutoff."""

import shutil
from pathlib import Path

BASE = "https://goldencopy.gleif.org/storage/golden-copy-files/2026/12/21/"
BATCH = "20261221-1600-gleif-goldencopy-"
FILES = {
    "lei2": ("1316048", 3535322, "length(lei)=20"),
    "rr": ("1316090", 495890, "relationship_type IS NOT NULL"),
    "repex": ("1316138", 6563551, "length(lei)=20"),
}
FIELDS = {
    "lei2": """LEI, "Entity.LegalName" AS legal_name,
        "Entity.OtherEntityNames.OtherEntityName.1" AS other_name,
        "Entity.TransliteratedOtherEntityNames.TransliteratedOtherEntityName.1" AS transliteration,
        "Entity.LegalAddress.Country" AS legal_country,
        "Entity.HeadquartersAddress.Country" AS headquarters_country,
        "Entity.LegalJurisdiction" AS jurisdiction,
        "Entity.RegistrationAuthority.RegistrationAuthorityID" AS authority,
        "Entity.RegistrationAuthority.RegistrationAuthorityEntityID" AS registry_id,
        "Entity.EntityStatus" AS entity_status,
        "Registration.RegistrationStatus" AS registration_status""",
    "rr": """"Relationship.StartNode.NodeID" AS start_id,
        "Relationship.StartNode.NodeIDType" AS start_type,
        "Relationship.EndNode.NodeID" AS end_id,
        "Relationship.EndNode.NodeIDType" AS end_type,
        "Relationship.RelationshipType" AS relationship_type,
        "Relationship.RelationshipStatus" AS relationship_status,
        "Registration.RegistrationStatus" AS registration_status""",
    "repex": """LEI, "Exception.Category" AS category,
        "Exception.Reason.1" AS reason, "Exception.Reason.2" AS reason_2,
        "Exception.Reason.3" AS reason_3, "Exception.Reason.4" AS reason_4,
        "Exception.Reason.5" AS reason_5""",
}


def groups(source):
    return {
        "gleif-v1": {
            key: source(
                BASE + folder + "/" + BATCH + key + "-golden-copy.csv.zip",
                {key: check},
                reader="gleif",
                transport="stream",
                max_bytes=600_000_000,
            )
            for key, (folder, _, check) in FILES.items()
        }
    }


def materialize(db, key, archive, scratch):
    path = Path(scratch) / "gleif.csv"
    with archive.open(BATCH + key + "-golden-copy.csv") as src, path.open("wb") as out:
        shutil.copyfileobj(src, out, 4194304)
    db.execute(
        f"""CREATE TABLE {key} AS SELECT {FIELDS[key]} FROM read_csv(?,
        header=true, all_varchar=true, delim=',', quote='"', escape='"', max_line_size=8000000)
        """,
        [str(path)],
    )
    path.unlink()
    if db.execute(f"SELECT count(*) FROM {key}").fetchone()[0] != FILES[key][1]:
        raise ValueError(f"Unexpected GLEIF row count for {key}")
