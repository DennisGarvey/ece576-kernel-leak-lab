# Kernel Leak Lab instructor guide

## Distribute the lab

After approval, publish the contents of `student/` at the root of the student repository. Give students access so they can use GitHub’s **Download ZIP** option. Keep the answer key, simulator, and verifier with the instructor materials. Match the distributed instance ID in `manifest.json` to the ID in `instructor/answer-key.json`. [Student repository](https://github.com/DennisGarvey/ece576-kernel-leak-lab-student)

Students choose between two notebooks.

- `Kernel_Leak_Lab.ipynb` supplies the analysis and plots. Students select acquisitions, interpret rankings, choose weights, and explain validation and defense results.
- `Kernel_Leak_Lab_Advanced.ipynb` asks students to calculate HW and HD, implement CPA, produce and interpret plots, and compute validation scores and ranks. Its supplied cells manage packet access, acquisition, freezing, and submission.

## Run the lab

1. Have students use the guided kernel to check the relationship between predicted bit flips and measured power. The known first weight is 37 and the guided target is −53.
2. For the challenge, students use the first weight in their instance manifest and recover targets 1–3 in order. They can acquire up to 256 discovery traces and reserve 64 for validation.
3. Ask students to record an acquisition prediction before collecting each batch. Start with 32 diverse inputs, then inspect the candidate rankings and runner-up gaps before deciding what to acquire next. Every batch counts toward the same budget for all three targets.
4. Have students freeze their three guesses before opening validation. If they revise a tuple based on those observations, use fresh validation data for the revised tuple.
5. Compare the defense packets after freezing. The storage-encryption condition shares the baseline observations and represents unchanged switching during inference. The more-noise condition increases the independent noise standard deviation from 5 to 10 arbitrary units.

If a student exhausts the discovery budget with inconclusive results, have them retain their acquisition ledger and evidence. You can authorize a fresh run. The notebook records the session budget and selections in the local Python process, so review the ledger as part of the submission.

## Verify submissions

Collect the completed notebook and `submission.json` for the beginner version or `submission-advanced.json` for the advanced version. From the instructor checkout, run:

```sh
python3 instructor/verify.py path/to/submission.json
```

The verifier matches the instance ID and reports the number of exact target matches. Review the worked HD calculation, acquisition observations, candidate evidence, validation, defense explanation, threat model, and transfer answer. For the advanced version, also review the analysis code, validation calculations, and figures. Communicate collaboration and AI assistance policies to students separately.

## Generate and check a dataset

Use Python 3.10 or newer with the dependencies in `student/requirements.txt`. Run these commands from the instructor checkout:

```sh
python3 instructor/build.py
python3 instructor/check_release.py
```

Generation replaces the packets, manifest, and answer key with a matched set for a new instance. Save the distributed materials and matching key before generating another instance for a class.

The check runs against `student/` and verifies recovery and validation for both versions, acquisition limits, submission export, and exact verification.
