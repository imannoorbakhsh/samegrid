from samegrid import demo


def test_demo_counts_alarms_for_both_tests(capsys):
    demo.main(repeats=3)
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 6
    for (name, effect), line in zip(demo.CASES, lines[2:4], strict=True):
        naive, block = demo.count_alarms(effect, 3, demo.SEED)
        assert line.startswith(name) and f"{naive} of 3" in line and f"{block} of 3" in line
