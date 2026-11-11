# Instructor guide

Give students access to the student repository or the ZIP under `release/`. Keep this directory, including the answer key, simulator, and end-to-end check, with the instructor materials. There are no challenge weights or generation seeds in the student source or metadata. The power observations intentionally reveal information that CPA can exploit.

## Run and regenerate

Python 3.10+ and NumPy suffice to generate a release:

```sh
python3 instructor/build.py
python3 instructor/check_release.py
```

Regeneration overwrites the current packets, key, manifest, and ZIP with a new screened instance. Archive the old ZIP and matching key first if a class is using it. Do not regenerate between assignment and grading. Students open the notebook using the instructions in their ZIP.

## Verify submissions

```sh
python3 instructor/verify.py path/to/submission.json
```

The verifier requires the matching instance ID and reports the number of exact target matches. It does not certify learning, ledger authenticity, or the student's identity. Review their evidence notes and completed notebook manually. Suggested marks appear in the notebook; give analysis credit for justified inconclusive conclusions.

## Facilitation

Use 10 minutes briefing, 12 calibration, 15 guided extraction, 25 investigation, 15 defenses, and 13 validation/submission. Students should predict an acquisition's usefulness before collecting it. Reserve 64 executions for validation; up to 256 are for discovery. The exact match verifier is instructor-held, rather than an unlimited guessing oracle.

The intended route starts with 32 diverse inputs and adds diverse batches toward 256. One full noisy instance is screened for sequential recovery at 256 and validation at 64; success is not guaranteed for every shorter subset or mixed acquisition route. A student who uses the entire budget on narrow/repeated inputs may fail. For a rescue, explicitly permit a fresh investigation/instance and retain the failed-run evidence. Do not claim that restarting or packet inspection is technically prevented.

In the guided example, the first secret target is −53. In the challenge, use `answer-key.json`. Students recover only indices 1–3 after known index 0. Validate before examining defense packets. If a student revises guesses after seeing validation, they need a fresh validation dataset; the UI does not authorize treating a reused batch as fresh.

The storage-encryption packet is identical to the baseline by construction: it represents encrypted storage with unchanged MAC leakage during inference. No encryption implementation is included. The noise packet increases total independent-noise standard deviation from 5 to 10. Have students compare evidence rather than infer a security guarantee from one ranking. Masking and desynchronization are discussion extensions, not implemented defenses.

## Assessment and AI

Use the six evidence notes and an individual transfer question to check understanding. Ask for concise explanations grounded in observed data. Allow or restrict AI according to course policy; this package does not prevent assistants from solving the task.

## Limits and pilot checklist

This is exact-model CPA of a synthetic untrained kernel on an isolated sequential MAC lane. It does not reproduce real GPU power, train MNIST, recover a whole model, implement masking, or measure physical traces. The local frozen selection and budget are reversible and logs are editable.

Before assigning marks, pilot the notebook with one undergraduate: check setup, signed arithmetic comprehension, acquisition rerun behavior, recognition of ambiguous evidence, willingness to revisit a prefix, and time to submission. Use the rescue route rather than allowing setup problems to consume the learning time. The end-to-end script checks computation and notebook execution, not a human usability study.

## Beginner and advanced versions

Both notebooks are included in the same student ZIP and use the existing instance and answer key. `Kernel_Leak_Lab.ipynb` is the beginner version; its supplied analysis and plotting remain available. `Kernel_Leak_Lab_Advanced.ipynb` preserves the experiment but leaves numerical implementations blank. It explicitly requires HW/HD calculations, a trace graph, calibration scatter plot, HW/HD candidate curves, three-target recovery figures, a trace-count comparison, validation comparison graph, and defense curves, each with an explanation.

Both notebooks import `Investigation` from `lab.py`. The advanced notebook uses its packet, budgeting, freezing, raw-validation, and submission functions in the supplied cells, while leaving statistical analysis and plotting blank. The same analysis helpers remain available, but the advanced notebook does not direct students to use them. Students compute validation scores and ranks, then record them. The instructor must review those computations; format acceptance does not establish statistical correctness. The exact verifier accepts submissions from either version.

Both notebooks and their supporting modules are included in the ZIP. The advanced notebook leaves analysis cells blank without imposing restrictions on helper-function use. The advanced notebook requires more implementation effort, so determine its session plan separately from the beginner pilot schedule.

The release check executes blank advanced cells as a scaffold smoke check and independently exercises the advanced raw-data/validation/export path with an instructor-side scalar CPA implementation. It does not fill in the distributed advanced notebook or certify a student's eventual implementation.
