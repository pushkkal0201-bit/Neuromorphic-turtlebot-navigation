# Matched course design

[EXP029 protocol](../EXP029/README.md) crosses 20 starting heights with three noise levels. The controllers share draws within each case. The 60 cases reuse one map. Score sampled contact before finish and finish before timeout. Report elapsed time only for finishes. The threshold rule lacks equivalent memory.

```mermaid
flowchart LR
 A[Start and noise] --> B[Matched policies]
 B --> C[Contact or finish or timeout]
 C --> D[Compare commands]
 D --> E[Aggregate by noise]
```

[Detection studies](experiment-index.md) count sampled targets separately from clear frames. Dividing target hits by hits plus false frames would mix units.
