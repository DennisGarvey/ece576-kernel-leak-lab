# Kernel Leak Lab

This lab investigates the confidentiality of machine learning model weights through simulated side-channel power leakage.

Students will perform Correlation Power Analysis (CPA) on the first layer of a simulated model to extract hidden parameters. The primary objective requires recovering three unknown weights using the first known weight as a baseline, with an extended challenge to recover the rest of the eight unknown weights of the 3x3 Kernel.

To keep the focus on hardware security analysis rather than software engineering, all necessary arithmetic and plotting infrastructure is provided. Students will instead concentrate on the core analytical decisions of a side-channel attack.

This repository contains the preliminary student notebook and the required trace acquisition packets. Instructions and setup details are located in README.md. Instructor verification, solutions, and evaluation guidelines can be found in instructor/GUIDE.md

## The lesson students should leave with

**Central concept:** protecting a model file does not automatically protect the values a device processes during ordinary inference. Known inputs and data-dependent register switching can reveal confidential weights.

After the activity, students should be able to:

1. Calculate one fixed-width accumulator update and its Hamming-distance prediction.
2. Compare predictions for candidate weights against measurements **across executions**, using Pearson correlation.
3. Support a weight estimate with a ranking, runner-up comparison, and independent validation; recognize insufficient evidence.
4. Explain why constant execution time and encrypted model storage do not, by themselves, remove the modeled power leakage.
5. State the attacker's access and distinguish this teaching model from extracting a complete modern accelerator model.

<!--The connection to applied cryptography is the CPA method and implementation leakage: a cryptographic algorithm or file encryption can be correct while the surrounding implementation leaks processed secrets. The secret here is an AI model weight rather than an AES key. Do not describe this as breaking AES or as using an AES S-box leakage function.-->

## Player mission and success

Students join a fictional evaluation team assessing **WPInference**, a simulated edge inference accelerator. The model vendor protects its model file, but an evaluator has supplied captured power traces. Students must determine whether a small part of the first convolution kernel can be recovered without reading the file.

The model utilizes a 3×3 kernel, of its nine weights, the first is disclosed for calibration, the next three are required targets that the student must identify, and the remaining five are optional. The lab provides an acquisition ledger, a trace viewer, candidate rankings, and an evidence log.

**Challenge win:** Utilize CPA to extract the model weights and submit the three exact target weights to an instructor-held verifier.

**Learning win:** Accompany the extracted weights with one worked Hamming Distance (H)D calculation, a justified acquisition choice, discovery/validation evidence, and a defense explanation. A correct tuple alone is not sufficient for full credit. An inconclusive result with sound evidence can earn most of the analysis credit.

<!--The game remains educational if points and the fictional story are removed: the acquisition decisions and evidence argument are the activity.-->

## Threat model, deliberate simplifications, and Assumptions

- **Secret:** selected signed int8 weights in one first-layer 3×3 kernel.
- **Known:** kernel size, target output location, row-major MAC order, input quantization, bias treatment, signed representation, accumulator width, and trace-to-operation timing.
- **Attacker capabilities:** submit quantized diagnostic inputs and obtain corresponding power observations. In the real scenario this would require measurement access to the device; in the lab, prerecorded synthetic traces replace the instruments.
- **Unavailable:** model-file reads, internal accumulator values, simulator source containing secrets, intermediate convolution outputs, and inference logits. The lab does not need functional inference outputs.
- **Device abstraction:** one sequential MAC lane, one selected convolution window, fixed schedule, and synchronized traces. Reset the accumulator once per execution, not once per weight.
- **Out of scope:** architecture extraction, private-input recovery, fault injection, complete-network reconstruction, cross-layer error propagation, parallel tensor-core leakage, and a security proof for any defense.

This is a simulated physical side-channel exercise. It does not measure the student's computer, and it does not imply that a remote prediction API exposes equivalent power traces. A parallel accelerator mixes activity from many units; this model focuses on a the single concept of model weight extraction lane for teaching.

## Exact mathematical contract

Use zero-based weight indices 0…8. Publish w₀; recover w₁, w₂, w₃ in order.

- Input xᵣ,ⱼ and weight wⱼ are signed int8 integers in [−128, 127]. Diagnostic inputs are direct quantized tensors with zero point 0. These patterns need not resemble handwriting.
- Convert operands to a wider signed integer **before multiplication**. The product is exact, then added to a signed 32-bit accumulator. There is no saturation, rounding, activation, or requantization inside this nine-MAC window.
- Bias is 0, or equivalently it is added after the observed MAC sequence. A₍ᵣ,₋₁₎ = 0; Aᵣ,ⱼ = Aᵣ,ⱼ₋₁ + xᵣ,ⱼwⱼ.
- Represent register states by u32(A) = A mod 2³² before XOR. Hᵣ,ⱼ = popcount(u32(Aᵣ,ⱼ₋₁) XOR u32(Aᵣ,ⱼ)). Do not use an unbounded signed Python XOR/popcount as the model.
- Nine int8 products sum to at most 147,456 in absolute value, so signed 32-bit arithmetic does not overflow in the required task. Modulo encoding still matters for negative states.

For candidate g at step j, reconstruct the preceding state separately for every trace:

    Aold[r] = sum(x[r,k] * recovered_weight[k] for k < j)
    H[r,g]  = popcount(u32(Aold[r]) XOR u32(Aold[r] + x[r,j]*g))
    score[g] = Pearson(H[:,g], traces[:, target_sample[j]])

Providing the first weight makes Aold known for the next MAC; it does not make Aold a single constant across executions. Later hypotheses depend on earlier recovered weights. If the next stage fails, revisit the preceding estimate rather than silently using the true accumulator.

The trace model is:

    T[r,t] = 20 + sum_j H[r,j] * pulse(t - center[j]) + epsilon[r,t]
    epsilon[r,t] ~ Normal(0, sigma^2)

For the feasibility model, traces have 108 sample indices, centers are 6 + 12j, and each pulse has five values [0.15, 0.6, 1, 0.6, 0.15]. Gain is +1 and the units are arbitrary. Start with sigma = 2 for guidance; sigma = 5 is a candidate challenge setting. These are educational parameters, not calibrated chip noise levels. Baseline and fixed positive gain do not change ideal Pearson rankings.

Calibrate polarity and the time mapping with the known MAC. The required version ranks **positive signed correlation** at predetermined centers. An extension can use absolute correlation for unknown polarity, but must check for negatively correlated aliases too. Do not maximize over the entire trace without validation: selecting among many candidate/time pairs can find accidental peaks.

### Identifiability checks are essential

A reset-to-zero model can contain exact aliases. For nonnegative x in [0,127], HW32(x·1) = HW32(x·2): multiplication by two only shifts the positive bit pattern. More traces of that same experiment cannot distinguish those two weights by this model. This equality does not generally extend to negative inputs in a fixed-width signed encoding.

Avoid resetting between MACs in the required challenge. Use diverse signed diagnostic inputs and pre-screen each target for constant predictions, identical predictions, and affine relationships that give |r| = 1. Do not assume every int8 weight is uniquely recoverable because there are only 256 candidates.

Pearson correlation is undefined for a constant hypothesis. A candidate weight of zero predicts zero HD for every execution under this model; do not turn its NaN into a winning score. For the introductory release, publish that required targets are nonzero and use screened kernels. A zero-weight extension needs calibrated mean/residual or likelihood reasoning rather than pure correlation alone.

## The 90-minute sequence

**0–10 minutes: briefing and prediction.** Introduce a kernel as nine multiply-adds. Show a model-file lock and ask students to predict whether it changes execution leakage. Explain threat access and distinguish weights from input data. Collect a brief initial answer.

**10–22 minutes: calibrate the instrument.** Students calculate one update by hand, compare HW and HD (e.g. 2 → 7 has HW(7)=3 but HD(2,7)=2), and locate the known MAC pulse. Reveal its predicted-versus-observed relation. Provide a bit-width visualizer.

**22–37 minutes: guided extraction.** Supply 128 diverse, low-noise traces. Students choose HD or HW, inspect rankings, select a weight, and explain why the runner-up is less convincing. Make incorrect choices informative: show the evidence discrepancy and allow revision.

**37–62 minutes: budgeted investigation.** Give a new screened kernel, a starter batch of 32 noisy traces, and an overall allowance of 320 raw traces. Offer additional batches of 32, 64, or 128: diverse signed patterns, low-diversity patterns, or repeated-input measurements. Students predict the value of a batch before acquiring it, then recover three weights sequentially. They can reserve 64 fresh diverse traces for validation and use up to 256 for discovery. All targets reuse the same executions; charge each raw execution once, not once per recovered weight. Repeated acquisitions also consume credits.

**62–77 minutes: defense lab.** Students predict and compare an unchanged-leakage scenario labeled encrypted storage and a higher-noise trace set. Encrypted storage is represented as a conceptual implementation property, not a simulated AES implementation. Ask what each protects and why the current CPA does or does not change. If time allows, show desynchronization as an extension; low unaligned correlation alone is not proof of resistance.

**77–90 minutes: submit and transfer.** Freeze the selected tuple before examining the fresh validation batch. Submit discovery and validation rankings without retuning on the validation data. If they change the tuple, mark the batch as discovery and require fresh validation or state the limit. End with a small new-case question: why are many repeated identical inputs insufficient, and what changes if the previous recovered weight was wrong?

For 75 minutes, shorten the briefing to 7 minutes, guidance to 10, and the independent investigation to 20; retain validation and the exit question. Do not add all-nine recovery or alignment work to the required path.

### Why each decision teaches something

Input diversity changes variation in the hypotheses. Repeating a fixed input can reduce measurement noise but cannot by itself create cross-input variation needed for this CPA calculation. Repeats are useful when there are multiple distinct input groups and students average within groups, retaining one prediction per distinct input.

The trace budget creates a tradeoff between more observations and different observations. A stable candidate ranking with a visible runner-up gap is evidence, not a calibrated probability of correctness. Validation tests whether the selection generalizes to fresh measurements. Sequential recovery makes the dependence on intermediate state visible.

## Evidence and grading proposal

These are suggested activity marks, not the instructor's supplied proposal-evaluation rubric.

- **20:** correct fixed-width update, HD calculation, and meaning of a candidate prediction.
- **20:** justified acquisition choice, an accurate trace ledger, and an observation that supports or changes the choice.
- **20:** candidate/runner-up evidence and separate validation; discussion of any unresolved ambiguity.
- **20:** recovery of the three target weights, with partial credit by target. Instructor-held exact check; no unlimited per-cell guessing oracle during the game.
- **15:** defense comparison and a stated residual risk or implementation cost.
- **5:** concise threat model and one limitation of the simulator.

Use a short individual transfer question even if students work in pairs. Suitable questions include diagnosing a constant-input dataset, correcting a signed-width mistake, or explaining a convincing but incorrect candidate after an earlier recovery error. Require an auditable experiment record and a concise evidence-based explanation; replace the proposal's request for a student's full “chain of thought” with these concrete deliverables.

AI assistance may explain concepts or help with code. Distinct screened datasets, logged predictions, fresh-case questions, and a brief individual explanation make answer copying less sufficient. None makes the task AI-proof; a capable assistant can perform CPA too. Assess understanding rather than claiming technical prevention.

## Delivery and keeping the secret out of the student package

**Recommended first release:** a Jupyter notebook with precomputed acquisition packets. Students choose a packet through a simple selector; all arithmetic, plots, and rankings are provided. NumPy handles analysis and Matplotlib handles plots. No GPU, oscilloscope, FPGA, deep-learning framework, trained network, or internet connection is necessary during the lab.

The instructor generates and screens datasets offline. Ship only input tensors, traces, public timing/quantization metadata, and student scaffolding. Keep actual weights, generation seeds that reveal them, solutions, and the exact verifier in instructor materials. A student-controlled local notebook cannot securely enforce a budget or hide weights embedded in its source: use the budget as a logged learning constraint, not a security claim. An LMS/instructor can verify the final tuple without adding a server to the lab.

The current feasibility script and its JSON explicitly contain answers. They are instructor design materials and must not be distributed as the student challenge.

Use synthetic kernels and test patterns for the minimum viable activity, labeled accordingly. If preserving the proposal's MNIST narrative is important, later substitute one actual quantized first-layer kernel and explicitly specify its preprocessing, scales, zero points, bias, and arithmetic. Re-run distinguishability and recovery screening on the chosen patches. Do not use mostly blank MNIST border windows; they may have little useful variation. Recovering three weights does not reconstruct a classifier or establish its accuracy.

## Feasibility evidence already produced

Run `python3 feasibility.py` in this folder with NumPy installed. It generates `feasibility-results.json`.

The fixed illustrative kernel is [37, −53, 91, −29, 18, −7, 44, 12, −61]. Weight 37 is disclosed; the three targets are −53, 91, −29. With seed 576, 256 uniform signed input patches and sigma=2, the script recovered all three. Correlations were approximately 0.977, 0.971, and 0.941; runner-up gaps were 0.014, 0.016, and 0.056. On a separate 64-trace validation acquisition, all three selected candidates ranked first.

Across 40 independently seeded synthetic acquisitions per setting for this fixed kernel, full sequential recovery succeeded 30/40 times at 32 traces and sigma=2, and 40/40 at 64, 128, and 256 traces. At sigma=5, success was 1/40 at 32 traces, 12/40 at 64, 29/40 at 128, and 39/40 at 256. These are small simulation sweeps with the exact generating leakage model, not estimates for physical devices, natural images, arbitrary kernels, or student completion rates.

The checks also cover negative-state bit encoding, the reset-to-zero alias example, constant-input failure, and perfect-correlation aliases for the three actual targets. They do not yet validate the student UI, defense experiments, acquisition-pack workflow, randomized kernels, MNIST preprocessing, or timing of a real undergraduate session. Those remain release work.

## Alignment with the supplied proposal criteria

**Topic mastery:** specify the secret, access, known architecture, intermediate state, leakage assumption, and sequential-MAC simplification. In the presentation, cover what changes on parallel accelerators and distinguish parameter extraction from input/architecture extraction.

**Undergraduate objective:** the five observable outcomes above narrow the lesson to one attack mechanism, evidence assessment, and defense interpretation.

**Game concept:** students make acquisition and stopping decisions, test hypotheses, use feedback, and argue a conclusion. Choosing among candidate weights alone would be too close to a quiz.

**Feasibility:** the core computation has been tested in software; the student activity can use offline packets and a notebook. Screen instances, provide a recovery hint and rescue packet, and pilot with an undergraduate before claiming a 90-minute completion rate. Hints should preserve access to the concept rather than punish learners.

## Presentation and reading priorities

Suggested 12–15 minute presentation: motivation and assets (2 min); one kernel and quantized MAC (2); threat model (2); HD and CPA across traces (4); game/evidence demonstration (2); defenses and parallel-hardware limits (2–3).

1. **Horváth et al., SoK (2024):** use for the taxonomy and explicit limits on extraction assumptions. It distinguishes model and input objectives and discusses parameter-extraction error propagation. [USENIX paper](https://www.usenix.org/system/files/usenixsecurity24-horvath.pdf).
2. **Batina et al., CSI NN (2019):** use as the direct research precedent for neural-network parameter/architecture extraction using side channels. Its reported experiments use EM observations on an ARM microcontroller; the proposed integer accumulator-power simulation is a pedagogical adaptation, not a reproduction. [USENIX](https://www.usenix.org/conference/usenixsecurity19/presentation/batina).
3. **Wei et al., I Know What You See:** use as related work on power leakage from a CNN accelerator, explicitly targeting input-image recovery rather than serving as the main weight-extraction precedent. [Paper](https://arxiv.org/abs/1803.05847).
4. **Horvath et al., Kraken (2026):** use in the final “what changes on real accelerators” discussion. It reports GPU-specific EM parameter-extraction methods; it does not make the lab a faithful GPU model. [v3](https://arxiv.org/abs/2603.02891v3).

The supplied spreadsheet also lists architecture-extraction repositories and accelerator/energy simulators. They are optional background: a high-level energy simulator is not automatically a sample-level data-dependent leakage generator. Avoid making them prerequisites for this first release.

## Implementation roadmap

Steps 1–4 below are implemented in the current teaching release. The end-to-end release check verifies archive isolation, sequential recovery, independent validation, budget/freeze behavior, export, instructor verification, defense pairing, and execution of every notebook code cell. Step 5 remains necessary before claiming classroom usability or completion-time results.

1. Build the guided student notebook and its bit-width/trace/ranking views.
2. Generate a small screened family of acquisition packets, including a deliberately uninformative input choice and a rescue packet.
3. Implement the ledger, frozen-selection validation step, evidence export, and instructor verification.
4. Generate and check the defense comparisons; describe exactly what each modification models.
5. Pilot with one undergraduate, observe decisions and misconceptions, then tune noise, time, hints, and the 320-trace budget. Keep all-nine recovery optional.
