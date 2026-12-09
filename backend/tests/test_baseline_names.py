import json
import re
from pathlib import Path

BASELINES = Path(__file__).parents[2] / "evals" / "baselines"
SUMMARIES = sorted(BASELINES.glob("*/*.summary.json"))


def test_name_verdict_matches_result():
    assert SUMMARIES
    for path in SUMMARIES:
        result = json.loads(path.read_text(encoding="utf-8"))["result"].lower()
        verdict = re.search(r"-(pass|fail)\.summary\.json$", path.name)
        assert verdict and verdict[1] == result, (
            f"{path.name}: name says {verdict and verdict[1]}, result is {result}"
        )
