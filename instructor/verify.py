"""Instructor-only exact check: python instructor/verify.py path/to/submission.json."""
import json
import sys
from pathlib import Path


def verify(submission, key):
    if submission.get("instance_id") != key["instance_id"]:
        raise ValueError("Submission belongs to a different instance.")
    guesses = submission.get("guesses")
    if not isinstance(guesses, list) or len(guesses) != 3 or any(type(v) is not int or not -128 <= v <= 127 for v in guesses):
        raise ValueError("Expected three signed int8 integer guesses.")
    matches = [a == b for a,b in zip(guesses,key["weights"][1:4])]
    return {"exact_matches":sum(matches), "targets":3, "technical_win":all(matches),
            "note":"Evidence notes and ledger need instructor review; local logs are editable."}


if __name__ == "__main__":
    key = json.loads(Path(__file__).with_name("answer-key.json").read_text())
    print(json.dumps(verify(json.loads(Path(sys.argv[1]).read_text()),key),indent=2))
