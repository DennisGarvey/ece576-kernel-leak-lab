# Kernel Leak Lab

Use Python 3.10 or newer. In this folder, run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyterlab Kernel_Leak_Lab.ipynb
```

Open the notebook from this folder so its packet paths resolve. Read the instructions, run cells in order, and edit your acquisition choices, previous guesses, final tuple, and evidence notes. Re-running acquisition spends another batch. Restarting the kernel resets your ledger; preserve one run for submission.

Submit the completed notebook and `submission.json`. The notebook explains each calculation and the meaning of its output. Record your acquisition predictions and candidate evidence as you investigate WPInference.
