"""Look for shared *names* across independently frozen public tables.

No contact, recipient ID, award key, raw description or person leaves the reader.
Never use a trademark or attorney to assign ownership.
"""

import hashlib
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb
import history
from cooling_rules import HERE, OTHER
from treasury_inputs import ingest, results, single, verified_years

from data.collections import cache, release

TM = "efecb10f7c3cd28b7293290a2b732e977c80a6e5d43a447a8ef65087279e3b00"
RAW = "data/case_file/data_0.parquet"
CATALOG = HERE.parents[1] / "data/collections"
ANCHORS = {
    "JINANJINGZHENGELECTRONICSCOLTD": "wafers",
    "CHINAENERGYLITHIUMCOLTD": "foil",
    "YANGZHOUTONGLEEREEFERCONTAINERCOLTD": "box",
    "LENOVOUNITEDSTATESINC": "label",
    "KUKAROBOTICSCORPORATION": "robotics",
    "LIAONINGFUANHEAVYINDUSTRYCOLTD": "foundry",
    "QINGDAOJINHUANGHAICONTAINERCOLTD": "containers",
}
PATENTS = ("GDMIDEAAIRCONDITIONINGEQUIPMENTCOLTD", "DILLAIRCONTROLSPRODUCTSLLC")


def attach_registry(db, root):
    lock = json.loads((CATALOG / "gleif-v1.json").read_bytes())
    cache.attach(db, root / "source-cache", lock, "reg")
    return results(
        db,
        """
        SELECT s.legal_name AS child,s.jurisdiction AS origin,s.registration_status AS state,
             r.relationship_type AS relation,t.legal_name AS consolidator,
             t.jurisdiction AS jurisdiction
        FROM reg.lei2 s
        LEFT JOIN reg.rr r ON s.LEI=r.start_id AND r.relationship_status='ACTIVE'
            AND r.registration_status='PUBLISHED'
        LEFT JOIN reg.lei2 t ON t.LEI=r.end_id
        WHERE s.legal_name IN ('CARRIER CORPORATION','CARRIER GLOBAL CORPORATION',
          'KUKA Robotics Corporation','LENOVO GROUP LIMITED','扬州通利冷藏集装箱有限公司',
                                '中国国际海运集装箱（集团）股份有限公司','美的集团股份有限公司')
        ORDER BY 1,4,5
    """,
    )


def attach_trademarks(db, root, scratch):
    lock = json.loads((CATALOG / "trademarks-v1.json").read_bytes())
    if release.identity(lock) != TM:
        raise ValueError("Trademark edition changed")
    cache.attach(db, root / "source-cache", lock, "tm")
    parts = json.loads((CATALOG / "trademark-parts.json").read_bytes())
    path = Path(scratch) / "case.parquet"
    archive = root / "source-cache" / (lock["sources"]["marks"]["sha256"] + ".zip")
    with ZipFile(archive) as z, z.open(RAW) as src, path.open("xb") as out:
        shutil.copyfileobj(src, out, 4 << 20)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != parts[RAW]["sha256"]:
            raise ValueError("Case file mismatch")
    db.read_parquet(str(path)).create_view("case_raw")


def load(db, root, scratch):
    manifest = json.loads((OTHER / "years.json").read_bytes())
    select = (OTHER / "sub-fields.sql").read_text()
    select += ", contains(upper(subaward_description),'CONTAINER') AS container_word"
    for i, (year, path, n) in enumerate(verified_years(root, manifest)):
        ingest(
            db,
            path,
            "filings",
            select,
            n,
            f"""prime_award_awarding_agency_code='097'
                AND subaward_action_date_fiscal_year='{year}'
                AND subaward_action_date::DATE BETWEEN
                    '{year - 1}-10-01' AND '{year}-09-30'""",
            append=i > 0,
            scratch=scratch,
        )


def historical_marks(db):
    """Specified corporate sequences only. Numeric roles carry no transaction dates."""
    return results(
        db,
        """
       WITH selected_marks AS (
         SELECT m.serial_no,m.mark_id_char AS mark,o.own_type_cd AS role,
                upper(trim(o.own_name)) AS party,m.filing_dt AS filed
         FROM tm.case_file m JOIN tm.owner o USING(serial_no)
         WHERE m.mark_id_char IN ('DILL','THINKPAD','MIDEA')
           AND o.own_type_cd BETWEEN '10' AND '69'
       )
       SELECT serial_no,mark,min(filed)::VARCHAR AS filed,
           max(party) FILTER(role='30') AS registrant,
           list(DISTINCT role || ' ' || party ORDER BY role || ' ' || party)
               FILTER(role>'30') AS later_roles
       FROM selected_marks
       GROUP BY serial_no,mark
       HAVING countif(role='30')=1 AND (
          (mark='THINKPAD' AND countif(role='30' AND
             party='INTERNATIONAL BUSINESS MACHINES CORPORATION')=1
             AND countif(role='33' AND party LIKE 'LENOVO PC INTERNATIONAL%')=1)
          OR (mark='DILL' AND countif(role='47'
              AND party='DILL AIR CONTROLS PRODUCTS, LLC')=1)
          OR (mark='MIDEA' AND countif(role>'30' AND party='MIDEA GROUP CO., LTD.')=1
              AND countif(role='30' AND party LIKE 'GD %')=1)
       ) ORDER BY mark,serial_no
    """,
    )


def report_counts(db):
    return results(
        db,
        """
      WITH base AS (
         SELECT 'all' AS cohort,* FROM sellers
         UNION ALL SELECT 'FY2023_26',* FROM sellers WHERE fy>=2023
         UNION ALL SELECT 'FY2011_22',* FROM sellers WHERE fy<2023
         UNION ALL SELECT 'positive_and_funded',* FROM sellers WHERE fund='097' AND amount>0
         UNION ALL SELECT 'FY2023_26_positive_and_funded',* FROM sellers
               WHERE fund='097' AND amount>0 AND fy>=2023
      )
      SELECT cohort,count(*) AS reports,count(DISTINCT report) AS report_ids,
         count(DISTINCT seller) AS recipients,count(DISTINCT clean) AS names,
         count(DISTINCT award) AS prime_awards,count(DISTINCT buyer) AS primes,
         count(DISTINCT (award,seller,subnumber)) AS sub_keys,
         countif(fund='097') AS defense_funded,countif(amount>0) AS positive,
         countif(subnumber IS NULL OR trim(subnumber)='') AS missing_number,
         countif(performance IN ('CN','CHN')) AS performed_cn,
         countif(performance IN ('US','USA')) AS performed_us
      FROM base GROUP BY 1 ORDER BY 1
    """,
    )


def screen(db):
    db.execute("""
        CREATE MACRO norm(s) AS nullif(regexp_replace(upper(s),'[^A-Z0-9]','','g'),'');
        CREATE TEMP VIEW sellers AS
          SELECT *, norm(label) AS clean FROM filings
          WHERE country IN ('CN','CHN') AND regexp_full_match(seller,'[A-Z0-9]{12}');
        CREATE TEMP TABLE keys_cn AS SELECT DISTINCT clean FROM sellers WHERE clean IS NOT NULL;
        CREATE TEMP TABLE owners AS
          SELECT DISTINCT serial_no, norm(own_name) AS clean
          FROM tm.owner WHERE own_type_cd='10'
            AND own_entity_cd IN ('03','09','10','11','16','99')
            AND own_addr_country_cd='CN' AND own_nalty_country_cd='CN'
             AND norm(own_name) IS NOT NULL;
        CREATE TEMP TABLE filings_cn AS
          SELECT clean,serial_no,upper(trim(attorney_name)) AS exact_name,
                 norm(attorney_name) AS attorney_key FROM owners JOIN case_raw USING(serial_no);
        CREATE TEMP TABLE candidates AS FROM filings_cn SEMI JOIN keys_cn USING(clean);
        CREATE TEMP TABLE apps AS
          SELECT *,norm(applicant) AS clean FROM history;
        CREATE TEMP TABLE app_matches AS FROM apps SEMI JOIN keys_cn USING(clean);
        CREATE TEMP TABLE anchors(clean VARCHAR PRIMARY KEY, role VARCHAR);
    """)
    db.executemany("INSERT INTO anchors VALUES (?,?)", list(ANCHORS.items()))
    volume = single(
        db,
        """
        SELECT (SELECT count(*) FROM filings) AS reports,
               (SELECT count(*) FROM sellers) AS cn_reports,
               (SELECT count(DISTINCT seller) FROM sellers) AS cn_ids,
               (SELECT count(*) FROM keys_cn) AS cn_labels,
               (SELECT count(*) FROM history) AS apps,
               (SELECT count(DISTINCT id) FROM history) AS app_ids,
               (SELECT count(DISTINCT clean) FROM app_matches) AS app_keys,
               (SELECT count(*) FROM app_matches) AS applications_matched,
               (SELECT count(DISTINCT serial_no) FROM filings_cn) AS filings_cn,
               (SELECT count(DISTINCT clean) FROM filings_cn) AS owner_keys,
               (SELECT count(DISTINCT clean) FROM candidates) AS tm_keys,
               (SELECT count(DISTINCT serial_no) FROM candidates) AS marks,
               (SELECT count(DISTINCT clean) FROM candidates
                   SEMI JOIN app_matches USING(clean)) AS combined
    """,
    )
    if volume["apps"] != volume["app_ids"] or not volume["combined"]:
        raise ValueError("Missing or nonunique application IDs, or no crossover")
    if db.sql("FROM candidates ANTI JOIN anchors USING(clean)").fetchall():
        raise ValueError("New name requires review")
    marks = results(
        db,
        """
        SELECT m.clean,m.serial_no,f.mark_id_char,
               f.filing_dt::VARCHAR AS filed,f.registration_dt::VARCHAR AS registered,
               f.cancel_dt::VARCHAR AS canceled,
               bool_or(regexp_matches(upper(s.statement_text),'LITHIUM NIOBATE')) AS niobate,
               bool_or(regexp_matches(upper(s.statement_text),'BATTERIES')) AS batteries
        FROM candidates m JOIN tm.case_file f USING(serial_no) JOIN tm.statement s USING(serial_no)
        WHERE starts_with(s.statement_type_cd,'GS')
        GROUP BY ALL ORDER BY 2
    """,
    )
    # The observed record supplies the attorney string. The vintage does not
    # establish who represented the applicant at filing or at procurement.
    breadth = results(
        db,
        """
        WITH measured AS (
          SELECT m.serial_no AS seed,f.*,
            m.exact_name=f.exact_name AS same,
            levenshtein(m.attorney_key,f.attorney_key) AS edits
          FROM candidates m CROSS JOIN filings_cn f
          WHERE m.attorney_key IS NOT NULL AND f.attorney_key IS NOT NULL
        )
        SELECT seed, count(DISTINCT clean) FILTER(same) AS exact,
           count(DISTINCT serial_no) FILTER(same) AS records_exact,
           count(DISTINCT clean) FILTER(edits=0) AS normalized,
           count(DISTINCT clean) FILTER(edits<=1) AS near
        FROM measured GROUP BY 1 ORDER BY 1
    """,
    )
    patent = results(
        db,
        """
        SELECT clean,count(*) AS applications,min(y) AS first_year,max(y) AS last_year,
          countif(regexp_matches(upper(title),
             'AIR CONDITION|REFRIGER|COMPRESSOR|HEAT PUMP')) AS hvac,
          countif(regexp_matches(upper(title),'LITHIUM|LITHIATION|LITHIOPHILIC')) AS lithium
        FROM apps WHERE clean IN (SELECT clean FROM keys_cn) OR clean IN (?,?)
        GROUP BY 1 ORDER BY 1
    """,
        PATENTS,
    )
    reports = results(
        db,
        """
        SELECT a.role,count(*) AS n,countif(amount>0) AS positive,
          count(DISTINCT seller) AS ids,count(DISTINCT buyer) AS primes,
          count(DISTINCT award) AS prime_awards,count(DISTINCT fy) AS years,
          count(DISTINCT (award,seller,subnumber)) AS sub_keys,
          min(fy) AS start_year,max(fy) AS end_year,
          countif(fund='097') AS defense_funded,countif(country IN ('CN','CHN')) AS cn_recipient,
          countif(performance IN ('CN','CHN')) AS performed_cn,
          countif(performance IN ('US','USA')) AS performed_us,
          countif(fund='097' AND amount>0) AS funded_positive,
          countif(norm(seller_parent)=a.clean) AS self_parent,
          countif((a.role IN ('containers','box') AND container_word) OR scope=a.role)
              AS matches_description,
          countif(scope='engineering') AS engineering,
          countif(a.role='box' AND upper(seller_parent)='AIA COMPANY LIMITED BEIJING BRANCH')
              AS other_parent
        FROM filings JOIN anchors a ON norm(label)=a.clean
        WHERE regexp_full_match(seller,'[A-Z0-9]{12}')
          AND IF(a.role IN ('robotics','label'),country IN ('USA','US'),country IN ('CN','CHN'))
        GROUP BY 1 ORDER BY 1
    """,
    )
    if len(marks) != volume["marks"] or len(breadth) != len(marks) or len(reports) != len(ANCHORS):
        raise ValueError("Unreviewed or missing evidence")
    return {
        "coverage": volume,
        "marks": marks,
        "counsel": breadth,
        "patents": patent,
        "reports": reports,
        "cn_comparison": report_counts(db),
        "title_history": historical_marks(db),
        "hudson": hudson_history(db),
    }


def hudson_history(db):
    """Compare legal suffixes on the same marks. Keep all attorney strings private."""
    db.execute("""
        CREATE TEMP TABLE named_marks AS
        SELECT DISTINCT serial_no, own_type_cd AS role, norm(own_name) AS party
        FROM tm.owner
        WHERE own_type_cd BETWEEN '10' AND '69' AND upper(own_name) LIKE '%HUDSON%TECHNOLOG%'
          AND norm(own_name) IN ('HUDSONTECHNOLOGIESINC','HUDSONTECHNOLOGIESCOMPANY',
                                'HUDSONTECHNOLOGIESCORPORATION','HUDSONTECHNOLOGIESCO');
        CREATE TEMP TABLE appearances AS
        SELECT n.*, filing_dt, norm(attorney_name) AS counsel
        FROM named_marks n JOIN case_raw USING(serial_no);
    """)
    suffixes = results(
        db,
        """
        SELECT party, count(DISTINCT serial_no) AS marks,
            count(DISTINCT counsel) AS counsel_keys
        FROM appearances GROUP BY party ORDER BY 1
    """,
    )
    same_mark = single(
        db,
        """
        SELECT count(DISTINCT a.serial_no) AS shared,
         count(DISTINCT a.serial_no) FILTER (a.role='30' AND b.role>'30') AS parent_to_company,
         count(DISTINCT a.serial_no) FILTER (b.role='30' AND a.role>'30') AS company_to_parent,
         count(DISTINCT a.serial_no) FILTER (a.role='10' AND b.role='10') AS co_filed
        FROM appearances a JOIN appearances b USING(serial_no)
        WHERE a.party='HUDSONTECHNOLOGIESINC' AND b.party='HUDSONTECHNOLOGIESCOMPANY'
    """,
    )
    same_counsel = single(
        db,
        """
        WITH cut AS (
          SELECT a.counsel, bool_or(a.serial_no<>b.serial_no) AS other_mark
          FROM appearances a JOIN appearances b USING(counsel)
          WHERE a.party='HUDSONTECHNOLOGIESINC' AND b.party='HUDSONTECHNOLOGIESCOMPANY'
          GROUP BY a.counsel
        ), sample AS (
          SELECT serial_no FROM case_raw SEMI JOIN cut ON norm(attorney_name)=counsel
        )
        SELECT (SELECT count(*) FROM cut) AS shared,
            (SELECT count(*) FROM cut WHERE other_mark) AS across_marks,
            count(DISTINCT norm(own_name)) AS applicant_keys
        FROM tm.owner SEMI JOIN sample USING(serial_no) WHERE own_type_cd='10'
    """,
    )
    shared_marks = results(
        db,
        """
        SELECT a.serial_no, m.mark_id_char AS mark, m.filing_dt::VARCHAR AS filed,
          string_agg(DISTINCT a.role,',' ORDER BY a.role) AS inc_roles,
          string_agg(DISTINCT b.role,',' ORDER BY b.role) AS company_roles
        FROM appearances a JOIN appearances b USING(serial_no)
         JOIN tm.case_file m USING(serial_no)
        WHERE a.party='HUDSONTECHNOLOGIESINC' AND b.party='HUDSONTECHNOLOGIESCOMPANY'
        GROUP BY 1,2,3 ORDER BY 1
    """,
    )
    if len(shared_marks) != same_mark["shared"]:
        raise ValueError("Unresolved Hudson mark")
    return {
        "overlap": shared_marks,
        "legal_names": suffixes,
        "same_serial": same_mark,
        "same_counsel": same_counsel,
    }


def run(root):
    config = {"threads": 3, "memory_limit": "7GB", "max_temp_directory_size": "0B"}
    ram = Path("/dev/shm")
    with (
        TemporaryDirectory(dir=ram if ram.is_dir() else None) as work,
        duckdb.connect(config=config) as db,
    ):
        load(db, root, work)
        history.project(db, history.files(root / "patents-history"), root / "source-cache")
        attach_trademarks(db, root, work)
        return screen(db) | {"registry": attach_registry(db, root)}
