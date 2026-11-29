# Kernel Leak Lab

Kernel Leak Lab is an exercise in Correlation Power Analysis (CPA). Students recover three weights from a simulated first-layer convolution kernel by comparing predicted accumulator bit flips with power traces.

The lab examines how inference can reveal model weights through power leakage even when the model file is protected. Students choose which traces to collect, compare competing weight guesses, and test their selections on fresh measurements.

- **Beginner:** Follow guided calculations, plots, candidate rankings, and validation.
- **Advanced:** Write the analysis and plotting code and explain the results.

Both notebooks use the same dataset and acquisition budget. Publish the contents of `student/` at the root of the student repository after approval. Students can use GitHub’s **Download ZIP** option and follow the setup and submission instructions in the student README. Keep the answer key, simulator, and verifier with the instructor materials. [Student repository](https://github.com/DennisGarvey/ece576-kernel-leak-lab-student)

The instructor guide covers distribution, dataset generation, and submission verification. The lab reference explains the design rationale, attack model, and workflow. [Instructor guide](instructor/INSTRUCTOR_GUIDE.md) · [Lab reference](CHALLENGE_DESIGN.md)
