def test_exit_code_1_counts_as_error(play):
    metrics, _ = play(("run_command", {"command": "exit 1"}))
    assert metrics.tool_errors == 1


def test_exit_code_2_counts_as_error(play):
    metrics, _ = play(("run_command", {"command": "exit 2"}))
    assert metrics.tool_errors == 1


def test_exit_code_0_is_no_error_even_if_output_mentions_one(play):
    metrics, results = play(("run_command", {"command": "echo 'EXIT_CODE: 1'"}))
    assert results[0].startswith("EXIT_CODE: 0")
    assert metrics.tool_errors == 0
