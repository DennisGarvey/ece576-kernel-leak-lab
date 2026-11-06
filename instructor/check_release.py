"""End-to-end release checks, including notebook execution without student answers."""
import json
import os
import sys
import tempfile
import zipfile
import math
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "student"))
sys.path.insert(0, str(ROOT / "instructor"))
import numpy as np
from lab import Investigation, ranking, predictions, hw32, plot_candidates
from verify import verify


def scalar_analysis(inputs, traces, prefix, target):
    """Independent instructor reference: scalar fixed-width HD and Pearson."""
    measured = [float(row[6 + 12*target]) for row in traces]
    ym = sum(measured)/len(measured)
    scores = {}
    for guess in range(-128, 128):
        predicted = []
        for row in inputs:
            old = sum(int(row[k])*int(w) for k,w in enumerate(prefix))
            new = old + int(row[target])*guess
            predicted.append(((old & 0xffffffff) ^ (new & 0xffffffff)).bit_count())
        xm = sum(predicted)/len(predicted)
        denominator = math.sqrt(sum((x-xm)**2 for x in predicted)*sum((y-ym)**2 for y in measured))
        if denominator:
            scores[guess] = sum((x-xm)*(y-ym) for x,y in zip(predicted,measured))/denominator
    return scores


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
        assert sum(f.endswith(".ipynb") for f in files) == 2
        assert "kernel-leak-lab/lab.py" in files
        assert "kernel-leak-lab/lab_session.py" not in files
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

            # Solve using only the advanced session API and independent analysis.
            advanced = Investigation(Path(tmp) / "kernel-leak-lab")
            rejects(advanced.open_validation)
            rejects(lambda: advanced.load_packet("defense_baseline"))
            guided_x, guided_t = advanced.load_packet("guided")
            gs = scalar_analysis(guided_x, guided_t, [37], 1)
            assert max(gs, key=gs.get) == -53
            advanced.acquire("diverse",128,"Broad inputs should distinguish the state transition hypotheses.")
            advanced.acquire("diverse",128,"More observations should stabilize the close candidate rankings.")
            prefix = [advanced.known]
            for j in (1,2,3):
                scores = scalar_analysis(advanced.inputs,advanced.traces,prefix,j)
                prefix.append(max(scores,key=scores.get))
            assert prefix == key["weights"][:4]
            advanced.freeze(prefix[1:])
            vx, vt = advanced.open_validation()
            assert np.array_equal(vx, advanced.open_validation()[0])
            assert len(advanced.ledger) == 3  # opening twice costs validation once
            rejects(lambda: advanced.record_validation([]))
            evidence = []
            for j,g in enumerate(advanced.frozen,1):
                scores = scalar_analysis(vx,vt,prefix[:j],j)
                evidence.append({"index":j,"chosen":g,"held_out_r":scores[g],
                                 "rank":1+sum(s > scores[g] for s in scores.values())})
            assert all(row["rank"] == 1 for row in evidence)
            advanced.record_validation(evidence)
            advanced.notes = lab.notes.copy()
            result = json.loads(Path(advanced.export(Path(tmp)/"submission-advanced.json")).read_text())
            assert verify(result,key)["technical_win"]

    for name in ("storage_encryption",):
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
    import matplotlib.pyplot as plt
    oldcwd = Path.cwd()
    try:
        os.chdir(student)
        for name in ("Kernel_Leak_Lab.ipynb", "Kernel_Leak_Lab_Advanced.ipynb"):
            nb = json.loads((student/name).read_text())
            env = {"__name__":"__main__"}
            for cell in nb["cells"]:
                if cell["cell_type"] == "code":
                    source = "".join(cell["source"])
                    if "Advanced" in name:
                        assert not any(helper in source for helper in ("ranking(", "plot_candidates(", "hw32(", "cpa("))
                        assert "np." not in source and "plt." not in source
                    exec(compile(source,name,"exec"),env)
                    plt.close("all")
            assert env["lab"].validation is None
    finally:
        os.chdir(oldcwd)
    assert env["lab"].validation is None
    print("PASS: both notebooks, archive isolation, beginner and independent advanced recovery/validation/export, budgets, freezing, verifier, and defense pairing.")


if __name__ == "__main__":
    main()
