# Control paths

Conceptual composite. Each experiment uses a subset. The raw stop can override a neural decision.

```mermaid
flowchart TD
 G[Gazebo] --> R[ROS 2 scan]
 R --> S[Raw distance interlock]
 R --> H[Wake hysteresis]
 H --> E[Latency encoding]
 E --> L[LIF motors]
 L --> B[Brake history]
 R --> M[Spatial and temporal support]
 M --> A[Clutter history and adaptive threshold]
 A --> P[Geometric planner]
 B --> D[Wheel requests]
 P --> D
 D --> S
 S --> T[Stop or recovery or differential drive]
 T --> G
```

[Static neural path](../assets/diagrams/pipeline.svg) · [Motion illustration](../assets/animations/pipeline-flow.svg)

The [offline gate](../EXP028/wake028.py) bypasses encoding during sleep. The [Gazebo crossing](../EXP025B/yield025.py) includes a separate stopping policy. These are different control loops.
