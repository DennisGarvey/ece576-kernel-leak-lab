# Kernel Leak Lab — teaching release

The student activity is ready for a teaching pilot. It implements the 75–90 minute design in [CHALLENGE_DESIGN.md](CHALLENGE_DESIGN.md) with guided CPA, input acquisition choices, a logged trace budget, sequential recovery, frozen selection, independent validation, and paired defense comparisons.

**Distribute only `release/kernel-leak-lab-student.zip`.** The root feasibility files and `instructor/` contain answers or generation logic. Do not distribute the entire repository. The example guided kernel is separate from the randomly generated challenge kernel.

The ZIP contains beginner and advanced notebooks, public lab interfaces, quantization/timing metadata and shared synthetic measurement packets. The beginner notebook supplies analysis code; the advanced notebook requires students to implement the leakage calculations, statistics, rankings, validation, and graphs from scratch using `Investigation` in `lab.py` for packet and submission management. Installation instructions are inside. Runtime dependencies are NumPy, Matplotlib, and JupyterLab; no network or special hardware is needed after installation.

For instructor setup, regeneration, verification and limitations, see [instructor/GUIDE.md](instructor/GUIDE.md). The current release was screened for exact aliases and recovery on its intended diverse-input discovery and validation route. Student usability and real session completion time still require a pilot.
