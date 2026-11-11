# Kernel Leak Lab reference

Students evaluate **WPInference**, a simulated edge inference accelerator. They use Correlation Power Analysis (CPA) to recover three signed 8-bit weights from a 3×3 first-layer convolution kernel. The first weight is provided. The beginner notebook supplies the calculations and graphs, and the advanced notebook asks students to implement and explain the analysis.

## Design rationale

A model's weights can be valuable even when its architecture is public. Encrypting the model file protects the stored weights, but inference still uses those weights in arithmetic. The lab brings a technique from applied cryptography to that setting. CPA tests guesses for a secret by predicting how it affects a computation and comparing those predictions with physical observations. Here the secret is a kernel weight and the observation is power.

The first convolution layer gives students known inputs to every MAC in the selected window. A single lane and known sample positions let students concentrate on predicting register transitions. Providing weight 0 gives them a known accumulator state for the first unknown weight. Recovering three weights makes the dependence on earlier guesses visible while keeping the investigation small enough to follow each step.

In the first guided MAC, the accumulator starts at zero, so counting set bits and counting bit flips give the same result. The second MAC starts with a running sum, so the two models can make different predictions. Comparing them gives students a reason to choose a leakage model based on the operation they are observing.

The acquisition budget asks students to justify which observations they need. Diverse inputs can help distinguish candidate weights. Repeating one input can reveal the spread of measurement noise, but it supplies no variation in predicted leakage for CPA. Ranking candidates, checking the runner-up, and testing frozen guesses on fresh traces teach students to support a recovery claim with evidence beyond the largest correlation on the discovery data.

The defense comparison connects the attack to how weights are protected. The storage-encryption condition holds the modeled computation fixed. The noise condition changes the observations so students can examine how measurement quality affects the evidence. The beginner version gives students room to focus on the security reasoning. The advanced version also asks them to account for how they computed the evidence.

## Attack model

The evaluator chooses input patches and knows the kernel shape, order of multiply-accumulate (MAC) operations, arithmetic, and sample positions. Each input patch produces a synchronized simulated power trace. The evaluator uses those observations to estimate weights without access to the model file, internal accumulator values, or inference outputs. On a physical device, this attack model would require access to corresponding power measurements during inference.

WPInference models one sequential MAC lane for one convolution window. The nine MACs run in row-major order. Power leakage comes from transitions in the accumulator register. A parallel accelerator can combine activity from multiple units, which changes the leakage model and the information available to the evaluator.

## Accumulator and leakage model

Inputs and weights are signed int8 values from −128 through 127, with zero point 0. Widen both operands before multiplication. The signed 32-bit accumulator starts at zero for each execution and retains its running sum between MACs. Bias is zero. The nine additions fit within the accumulator's range and use exact arithmetic without rounding or saturation.

Let `x[r,k]` denote input position `k` in execution `r`, and `g` be a candidate weight for target index `j`. The prediction uses the previously selected weights:

```text
Aold[r] = sum(x[r,k] * weight[k] for k < j)
Anew[r,g] = Aold[r] + x[r,j] * g
H[r,g] = popcount(u32(Aold[r]) XOR u32(Anew[r,g]))
```

Here `u32(A)` is the encoding of `A` modulo 2³². The XOR marks the bit positions that change and the population count gives their Hamming distance (HD). Hamming weight (HW) counts the ones in a single state. HW of the new state equals HD for the first MAC because the accumulator starts at zero.

The simulator adds a pulse proportional to the HD at each MAC, along with a baseline and independent Gaussian noise:

```text
T[r,t] = 20 + sum_j H[r,j] * pulse(t - center[j]) + epsilon[r,t]
epsilon[r,t] ~ Normal(0, sigma^2)
center[j] = 6 + 12*j
```

Each trace has 108 samples. The five pulse values are `[0.15, 0.6, 1, 0.6, 0.15]`, with gain +1 and power in arbitrary units. The guided traces use `sigma = 2` and challenge traces use `sigma = 5`.

## Weight recovery and validation

For each candidate from −128 through 127, compute its predicted leakage across executions and compare it with the power sample at the target MAC center:

```text
score[g] = Pearson(H[:,g], T[:,center[j]])
```

The model uses positive gain, so larger signed correlations rank higher. Exclude undefined correlations from constant predictions. The zero-weight candidate produces constant zero HD, and the required targets are nonzero. Predictions that are identical or positively affine across the input set can produce tied correlations. Additional repetitions of those inputs leave such candidates indistinguishable.

The known weight at index 0 gives the preceding accumulator state for target 1. Recover targets 1, 2, and 3 in order. Recompute the preceding state for every execution and include all previously selected weights. If an early guess is wrong, later state predictions can also be wrong. Compare the leader and runner-up, and reassess an earlier selection when later rankings provide weak evidence.

## Lab workflow

1. **Calibrate.** Compute HW and HD for example updates, inspect a guided trace, and correlate the known first MAC's predicted switching with power at sample 6.
2. **Compare leakage models.** Rank candidates for the second guided MAC using HW and HD, then explain which matches the accumulator model.
3. **Acquire discovery traces.** Choose batches of 32, 64, or 128 from diverse signed inputs, narrow inputs from 0 through 3, or repetitions of one patch. Record a prediction before each acquisition. Up to 256 discovery traces support all three target weights. Diverse inputs can separate candidate predictions. Repeated inputs expose measurement noise but give constant predictions when every row is identical.
4. **Validate.** Freeze the selected tuple before opening 64 fresh traces. Record each chosen weight's correlation and rank on this set. A revised tuple requires fresh validation data.
5. **Compare defenses.** Compare the baseline with the storage-encryption condition and the higher-noise condition. The storage-encryption packet represents unchanged inference arithmetic and shares the baseline measurements. The noise packet adds independent noise to the same measurements, increasing total noise standard deviation from 5 to 10 arbitrary units.
6. **Submit.** Include the completed notebook, frozen guesses, acquisition ledger, validation results, and evidence notes. The instructor verifies exact weight matches using the answer key for the assigned instance.
