from employmentcrew.tools.ats_check import report


def test_keywords_pass_still_lists_misses():
    lines = report([("text", True, ""), ("keywords", True, "18/19 (95%); missing: OAuth")])
    assert lines[1].startswith("PASS") and "missing: OAuth" in lines[1]
    assert lines[0].rstrip().endswith("text")
