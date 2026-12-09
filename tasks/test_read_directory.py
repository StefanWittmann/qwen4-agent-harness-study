def test_reading_a_directory_is_reported_not_raised(play, legacy):
    (legacy.WORKSPACE / "sub").mkdir()
    metrics, results = play(("read_file", {"path": "sub"}))
    assert results[0].startswith("FEHLER")
    assert metrics.tool_errors == 1
    assert metrics.report is not None


def test_reading_a_file_still_works(play, legacy):
    (legacy.WORKSPACE / "a.txt").write_text("hallo", encoding="utf-8")
    metrics, results = play(("read_file", {"path": "a.txt"}))
    assert results[0] == "hallo"
    assert metrics.tool_errors == 0
