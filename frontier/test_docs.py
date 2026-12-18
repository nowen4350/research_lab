import pytest
from check_docs import check


def test_only_published_studies_and_valid_sections_are_reachable(tmp_path):
    def write(name, data):
        target = tmp_path / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(data)
        return name

    files = {
        write(
            "research/README.md",
            "| Name | Link | \n|---|---|\n| Topic | [Start](test/#why--now) |\n",
        ),
        write(
            "research/test/README.md",
            "# Why · now?\n[See it](../../README.md#home)\n\n`[code](missing.md)`\n",
        ),
        write(
            "README.md",
            '<a id="home"></a>\n\n[Repository](research/)\n\n[Source](https://example.org)\n',
        ),
    }
    assert check(tmp_path, files) == (3, 3, 1)
    write("research/README.md", "[Moved](test/#old)")
    with pytest.raises(ValueError, match="missing section"):
        check(tmp_path, files)
    write("research/README.md", "[Private](../.local/archive.md)")
    write(".local/archive.md", "Private working copy")
    with pytest.raises(ValueError, match="outside the published"):
        check(tmp_path, files)
    write("research/README.md", "[Top](../README.md)")
    with pytest.raises(ValueError, match="index link"):
        check(tmp_path, files)
    with pytest.raises(ValueError, match="Expected study"):
        check(tmp_path, set())
