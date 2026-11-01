# Kernel Leak Lab

Use Python 3.10 or newer. In this folder, run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyterlab Kernel_Leak_Lab.ipynb
```

Installation needs internet access unless dependencies are preinstalled. The lab itself works offline. Open the notebook from this folder so its packet paths resolve. Read the instructions, run cells in order, and edit your acquisition choices, previous guesses, final tuple, and evidence notes. Re-running acquisition spends another batch. Restarting the kernel resets your ledger; preserve one run for submission.

Submit the completed notebook and `submission.json`. This is synthetic power analysis of an untrained kernel, with no physical hardware required. The local budget and frozen selection are learning aids; follow the instructor's experiment rules even though local files are editable.
