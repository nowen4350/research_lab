from distance import audit


def test_wrapping_and_poles():
    coords = [(0, 179.9), (0, -179.9), (89.9, 0), (89.9, 180), (50, 0)]
    report = audit(coords, step=1)
    assert report["hits"] == 4
    assert report["candidates"] < report["exhaustive"]
    assert audit([(0, 0), (0, 0)], step=1, km=0)["hits"] == 2
