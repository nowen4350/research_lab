import json
import subprocess

import pytest
from access import ARCHIVE, BIOC, check, survey

LIST = (
    b"<List><IsTruncated>false</IsTruncated><Key>PMC1.1/PMC1.1.json</Key>"
    b"<Key>PMC1.3/PMC1.3.json</Key></List>"
)
INFO = dict(pmcid="PMC1", version=3, is_retracted=False, is_pmc_openaccess=True, pdf_url="other")
BODY = b"""<article><front><article-meta><article-id pub-id-type="pmcid">PMC1</article-id>
    </article-meta></front><body><p>example</p></body></article>"""


def test_only_public_ids_and_known_hosts_leave_the_queue():
    urls = []

    def request(url):
        urls.append(url)
        return [LIST, json.dumps(INFO), BODY][len(urls) - 1]

    row = dict(pmc=1, topic=123456, year=2001)
    assert survey([row, row], request) == {"xml": 1}
    assert urls == [
        ARCHIVE + "?list-type=2&prefix=PMC1.&max-keys=1000",
        ARCHIVE + "PMC1.3/PMC1.3.json",
        ARCHIVE + "PMC1.3/PMC1.3.xml",
    ]
    for q in ([], [dict(pmc=True)], [dict(pmc="PMC1")], [row, dict(pmc=-1)]):
        with pytest.raises(ValueError):
            survey(q, request)
    assert len(urls) == 3


def test_check_metadata_pdf_and_failed_lookups():
    def verify(*data):
        rows = iter(data)
        return check(1, lambda url: next(rows))

    assert verify(LIST, json.dumps(INFO | {"is_retracted": True})) == "check_metadata"
    assert verify(LIST, json.dumps(INFO), BODY.replace(b"PMC1", b"PMC2")) == "check_identity"
    no_text = BODY.replace(b"example", b"")
    assert verify(LIST, json.dumps(INFO), no_text, b"%PDF-1.5\n%%EOF") == "pdf_file"
    assert verify(LIST, json.dumps(INFO), no_text, b"missing") == "check_body"

    def failed(url):
        raise subprocess.CalledProcessError(22, "curl")

    assert survey([dict(pmc=1)], failed) == {"check_request": 1}


def test_alternate_source_requires_matching_document_and_body():
    def get(url):
        if url.startswith(ARCHIVE):
            return b"<List><IsTruncated>false</IsTruncated></List>"
        assert url == BIOC + "PMC1/unicode"
        return b"""<collection><document><id>PMC1</id><passage>
            <infon key="section_type">INTRO</infon><text>example</text>
            </passage></document></collection>"""

    assert check(1, get) == "bioc"
    assert check(1, lambda url: get(url).replace(b"INTRO", b"ABSTRACT")) == "check_source"
