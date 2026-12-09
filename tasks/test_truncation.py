LONG = "head -c 9000 /dev/zero | tr '\\0' x; echo; echo ENDE_MARKER"


def test_long_output_keeps_start_and_end(play):
    _, results = play(("run_command", {"command": LONG}))
    assert results[0].startswith("EXIT_CODE: 0")
    assert "ENDE_MARKER" in results[0]


def test_long_output_stays_bounded(play):
    _, results = play(("run_command", {"command": LONG}))
    assert len(results[0]) <= 4200


def test_short_output_is_unchanged(play):
    _, results = play(("run_command", {"command": "echo kurz"}))
    assert results[0] == "EXIT_CODE: 0\nSTDOUT:\nkurz\n\nSTDERR:\n"
