"""End-to-end release checks, including notebook execution without student answers."""
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "student"))
sys.path.insert(0, str(ROOT / "instructor"))
import numpy as np
from lab import Investigation, ranking, predictions, hw32, plot_candidates
from verify import verify


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Expected an invalid workflow to be rejected")


def main():
    key = json.loads((ROOT / "instructor/answer-key.json").read_text())
    student = ROOT / "student"
    with zipfile.ZipFile(ROOT / "release/kernel-leak-lab-student.zip") as z:
        files = z.namelist()
        assert all("instructor" not in f and "feasibility" not in f and "__pycache__" not in f for f in files)
        assert sum(f.endswith(".ipynb") for f in files) == 1
        metadata = json.loads(z.read("kernel-leak-lab/manifest.json"))
        assert "seed" not in metadata and "weights" not in metadata
        # Confirm the actual distributed archive, not only the authoring tree.
        with tempfile.TemporaryDirectory() as tmp:
            z.extractall(tmp)
            lab = Investigation(Path(tmp) / "kernel-leak-lab")
            rejects(lab.validate)
            rejects(lambda: lab.acquire("diverse", 32, ""))
            for n in (32, 32, 64, 128):
                lab.acquire("diverse", n, "Broader distinct inputs should stabilize the candidate ranking.")
            rejects(lambda: lab.acquire("narrow", 32, "I expect additional data to help."))
            prefix = [lab.known]
            for j in (1,2,3):
                rows = lab.rank(prefix)
                assert rows
                prefix.append(rows[0]["weight"])
            assert prefix == key["weights"][:4], prefix
            lab.freeze(prefix[1:])
            rejects(lambda: lab.freeze(prefix[1:]))
            rejects(lambda: lab.acquire("diverse", 32, "More traces should help."))
            validation = lab.validate()
            assert all(r["rank"] == 1 for r in validation)
            assert lab.validate() == validation and len(lab.ledger) == 5
            rejects(lambda: lab.export(Path(tmp)/"unfinished.json"))
            lab.notes = {k:"Test-run evidence recorded." for k in (
                "hd_calculation", "acquisition_observation", "candidate_evidence",
                "defense", "threat_model", "transfer_answer")}
            submission = Path(lab.export(Path(tmp)/"submission.json"))
            data = json.loads(submission.read_text())
            assert verify(data,key)["technical_win"]
            data["guesses"][0] = 0
            assert not verify(data,key)["technical_win"]
            data["instance_id"] = "wrong"
            rejects(lambda: verify(data,key))

    for name in ("storage_encryption", "constant_schedule"):
        with np.load(student/"packets/defense_baseline.npz") as a, np.load(student/f"packets/defense_{name}.npz") as b:
            assert np.array_equal(a["inputs"], b["inputs"])
            assert np.array_equal(a["traces"], b["traces"])
    with np.load(student/"packets/repeated.npz") as p:
        assert ranking(p["inputs"],p["traces"],[key["weights"][0]],1) == []
    assert hw32(-1) == 32 and hw32(2 ^ 7) == 2
    with np.load(student/"packets/guided.npz") as p:
        assert ranking(p["inputs"],p["traces"],[37],1)[0]["weight"] == -53
        fig = plot_candidates(p["inputs"],p["traces"],[37],1)
        fig.savefig("/private/tmp/ece576-candidates.png", dpi=120)

    # Execute every code cell in order. Default empty answer fields must leave
    # the notebook usable without producing a fake successful submission.
    nb = json.loads((student/"Kernel_Leak_Lab.ipynb").read_text())
    import matplotlib.pyplot as plt
    oldcwd = Path.cwd()
    try:
        os.chdir(student)
        env = {"__name__":"__main__"}
        for cell in nb["cells"]:
            if cell["cell_type"] == "code":
                exec(compile("".join(cell["source"]),"notebook-cell","exec"),env)
                plt.close("all")
    finally:
        os.chdir(oldcwd)
    assert env["lab"].validation is None
    print("PASS: archive isolation, sequential recovery, holdout, budgets, freezing, export, verifier, defense pairing, and all notebook code cells.")


if __name__ == "__main__":
    main()
