"""Generate a screened release. Never distribute this directory or root feasibility files."""
import argparse
import json
import secrets
import sys
import zipfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from feasibility import simulate, recover, hypotheses, correlations, CANDIDATES


def build():
    student = ROOT / "student"; packets = student / "packets"
    packets.mkdir(exist_ok=True)
    # Rejection sampling: ensure the intended diverse-input route is solvable.
    for attempt in range(200):
        seed = secrets.randbits(64)
        rng = np.random.default_rng(seed)
        w = rng.choice(np.r_[np.arange(-127, 0), np.arange(1, 128)], 9).astype(np.int64)
        x = rng.integers(-128, 128, (256, 9), dtype=np.int64)
        traces = simulate(x, w, rng, 5.0)
        vx = rng.integers(-128, 128, (64, 9), dtype=np.int64)
        vt = simulate(vx, w, rng, 5.0)
        if recover(x, traces, int(w[0]))[0] != w[:4].tolist():
            continue
        if recover(vx, vt, int(w[0]))[0] != w[:4].tolist():
            continue
        good = True
        for j in (1, 2, 3):
            h = hypotheses(x, w[:j], j)
            r = correlations(h, h[:, int(w[j])+128])
            if CANDIDATES[np.isclose(abs(r), 1, atol=1e-10, rtol=0)].tolist() != [int(w[j])]:
                good = False
        if good:
            break
    else:
        raise RuntimeError("Could not screen an instance; inspect generation parameters.")
    instance = secrets.token_hex(6)
    def save(name, inputs, powers):
        np.savez_compressed(packets / f"{name}.npz", inputs=inputs.astype(np.int16), traces=powers)
    save("diverse", x, traces); save("validation", vx, vt)
    for name, inputs in [("narrow", rng.integers(0, 4, (256, 9), dtype=np.int64)),
                         ("repeated", np.repeat(x[:1], 256, axis=0))]:
        save(name, inputs, simulate(inputs, w, rng, 5.0))
    guide_w = np.array([37, -53, 91, -29, 18, -7, 44, 12, -61])
    gx = rng.integers(-128, 128, (128, 9), dtype=np.int64)
    save("guided", gx, simulate(gx, guide_w, rng, 2.0))
    # Same paired noise/input realization: labels do not claim AES was implemented.
    base = simulate(x, w, rng, 5.0)
    for name in ("defense_baseline", "defense_storage_encryption"):
        save(name, x, base)
    save("defense_more_noise", x, base + rng.normal(0, np.sqrt(100-25), base.shape))
    manifest = {"instance_id": instance, "known_first_weight": int(w[0]),
                "target_indices": [1,2,3], "centers": [6+12*j for j in range(9)],
                "width":32, "zero_point":0, "bias":0, "gain":1,
                "note":"Synthetic untrained kernel; nonzero targets; int8 operands; exact int32 accumulation."}
    (student / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    (ROOT / "instructor" / "answer-key.json").write_text(json.dumps(
        {"instance_id":instance, "weights":w.tolist(), "seed":seed,
         "screening_attempts":attempt+1}, indent=2)+"\n")
    release = ROOT / "release"; release.mkdir(exist_ok=True)
    with zipfile.ZipFile(release / "kernel-leak-lab-student.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(student.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.name not in ("submission.json", "submission-advanced.json", ".DS_Store"):
                z.write(f, Path("kernel-leak-lab") / f.relative_to(student))
    print(f"Screened instance {instance}; attempts={attempt+1}; student ZIP ready.")


if __name__ == "__main__":
    build()
