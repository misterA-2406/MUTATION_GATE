# MutationGate — Full Demo Narration Script

## 0:03–0:33 — Command Centre
"Generating coding tasks is easy. Knowing whether they're any good is the hard part. A task with weak tests can pass broken code, or fail a correct fix, and nobody notices. This is MutationGate, built by team ProofForge. Our idea: don't just generate coding tasks. Prove they're worth solving. You're looking at the command centre in archived evidence mode, so everything you'll see is recorded evidence from validated runs."

## 0:33–1:10 — Repo Intelligence
"Everything starts from a real repository. We pin Click, version 8.5.1, to one exact commit, so every task is grounded in code anyone can reproduce. Repository intelligence parses the Python source into syntax trees and maps what actually exists: modules, functions and classes. To be clear, the five tasks in this demo are curated feature blueprints for Click. We're not claiming it works on any repository."

## 1:10–1:44 — Task Studio
"Task Studio holds the five generated tasks. Each is a real feature request for Click, such as a human-readable byte-size parameter type, mutually exclusive options, and a pre-invoke hook on command groups. Open one, and you get the task description, a reference solution, and regression tests. The reference solution proves the task can be solved. The tests define what solved means."

## 1:44–2:10 — Adaptive Triad
"Now the core: the Adaptive Triad, three independent checks. MutationRunner injects small faults and asks whether the tests notice. OracleShield inspects the solution's code structure. AgentProbe runs baseline solvers to see whether the task separates good attempts from bad. In this recording AgentProbe used baseline mode. Live language-model evaluation needs an API key, and we did not run it."

## 2:10–2:34 — Mutation Explorer
"Here are the mutation diagnostics for the byte-size task. Twelve mutants were generated and executed. Five were killed and seven survived, a mutation score of zero point four one seven. Survivors show assertions that missed an injected fault. We show that openly, next to the triad's decision, so you can judge the evidence yourself."

## 2:34–3:10 — Harbor Centre
"Accepted tasks are exported in Harbor format, version zero point two five. Harbor Centre lists all five packages. In the recorded validation, the no-op solution scores zero and the reference oracle scores one on every task. Doing nothing fails, and the correct solution passes. These results come from archived validated runs in the manifest, not from a fresh Docker run in this video."

## 3:10–3:32 — Evidence Vault
"The Evidence Vault is the audit trail. For each task it records provenance, patch hashes, and verification records, so every claim in this demo traces back to a stored artifact."

## 3:32–3:48 — Calibration Lab
"The Calibration Lab compares mutation score with agent outcomes across forty runs. The correlation is zero, and we say so. With a sample this small, we report no relationship rather than overclaim one."

## 3:48–4:03 — Close
"A pinned repository, five curated tasks, three independent checks, Harbor packaging, and an evidence trail, with every result labeled archived or live. MutationGate doesn't just generate coding tasks. It provides evidence that they are worth solving."
