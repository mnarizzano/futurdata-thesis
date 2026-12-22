# Separation Guide — SYNTHETIC engineering validation

Complete tree: OR branches are alternatives, not one executable sequence. No combined total across alternatives.

## Starting Artifact

**Synthetic 1 kg cable**

- Mass: 1000 g (assumed)
- Materials: Copper (270 g (assumed)); PVC (730 g (assumed))

## AND-OR tree overview

OR alternatives at Synthetic 1 kg cable

- [Synthetic manual stripping](#process-1) → AND: PVC sheath, Insulated conductors
- [Synthetic motor stripping](#process-2) → AND: PVC sheath, Insulated conductors

Process at Insulated conductors

- [Synthetic inner separation](#process-3) → AND: Copper fraction, Inner PVC fraction

Process at Insulated conductors

- [Synthetic inner separation](#process-4) → AND: Copper fraction, Inner PVC fraction

## Output Artifact inventory

| Artifact | Mass | Material | Role |
| --- | --- | --- | --- |
| Synthetic manual stripping → PVC sheath | 420 g | PVC (420 g (assumed)) | Terminal |
| Synthetic inner separation → Copper fraction | 270 g | Copper (270 g (assumed)) | Terminal |
| Synthetic inner separation → Inner PVC fraction | 310 g | PVC (310 g (assumed)) | Terminal |
| Synthetic motor stripping → PVC sheath | 420 g | PVC (420 g (assumed)) | Terminal |
| Synthetic inner separation → Copper fraction | 270 g | Copper (270 g (assumed)) | Terminal |
| Synthetic inner separation → Inner PVC fraction | 310 g | PVC (310 g (assumed)) | Terminal |

## Contents

- [Process 1 — Synthetic manual stripping](#process-1)
- [Process 2 — Synthetic motor stripping](#process-2)
- [Process 3 — Synthetic inner separation](#process-3)
- [Process 4 — Synthetic inner separation](#process-4)

<a id="process-1"></a>

## Process 1 — Synthetic manual stripping

OR alternative at Synthetic 1 kg cable; not a consecutive operation after other alternatives.

Input Artifact: Synthetic 1 kg cable

### Ordered instructions

1. Synthetic incision
2. Synthetic removal

### AND — jointly produced output Artifacts

- PVC sheath — Terminal; 420 g; PVC (420 g (assumed))
- Insulated conductors — Intermediate / continuing; 580 g; Copper (270 g (assumed)); PVC (310 g (assumed))
  Continue with: [Synthetic inner separation](#process-3)

![AND-OR branch overview](complete-assets/519516544f55fc8899325ef4f86140970c0a2f00babc25d6eb5d96244c7ad14d.png)

### Engineering information

- Duration: 600 s (calculated, assumed inputs)
- Cost: 4.365 EUR (calculated, assumed inputs)
- Energy: 0 kWh (calculated, assumed inputs)
- Material losses: 0 g (calculated)
- Reported productivity: 6 kg/h (assumed)
- Reported cost: 4365 EUR/t (assumed)
- Reported energy: 0 kWh/kg (assumed)
- Mass balance: Balanced
- Calculated processing time: 600 s (calculated, assumed inputs)
- Mass discrepancy: 0 g (calculated, assumed inputs)
- Source: SYNTHETIC validation data; not a cable measurement
- Assumption: Reported total used separately from constituent breakdown
<a id="process-2"></a>

## Process 2 — Synthetic motor stripping

OR alternative at Synthetic 1 kg cable; not a consecutive operation after other alternatives.

Input Artifact: Synthetic 1 kg cable

### Ordered instructions

1. Synthetic incision
2. Synthetic removal

### AND — jointly produced output Artifacts

- PVC sheath — Terminal; 420 g; PVC (420 g (assumed))
- Insulated conductors — Intermediate / continuing; 580 g; Copper (270 g (assumed)); PVC (310 g (assumed))
  Continue with: [Synthetic inner separation](#process-4)

![AND-OR branch overview](complete-assets/0bc851a3784d742ae84e80fa748f21dd1f22c867a6dbe4e893fd63fffa2164df.png)

### Engineering information

- Duration: 45 s (calculated, assumed inputs)
- Cost: 0.415 EUR (calculated, assumed inputs)
- Energy: 0.01 kWh (calculated, assumed inputs)
- Material losses: 0 g (calculated)
- Reported productivity: 80 kg/h (assumed)
- Reported cost: 415 EUR/t (assumed)
- Reported energy: 0.01 kWh/kg (assumed)
- Mass balance: Balanced
- Calculated processing time: 45 s (calculated, assumed inputs)
- Mass discrepancy: 0 g (calculated, assumed inputs)
- Source: SYNTHETIC validation data; not a cable measurement
- Assumption: Reported total used separately from constituent breakdown
<a id="process-3"></a>

## Process 3 — Synthetic inner separation

OR alternative at Insulated conductors; not a consecutive operation after other alternatives.

Input Artifact: Insulated conductors

### Ordered instructions

1. Synthetic separate inner PVC and copper

### AND — jointly produced output Artifacts

- Copper fraction — Terminal; 270 g; Copper (270 g (assumed))
- Inner PVC fraction — Terminal; 310 g; PVC (310 g (assumed))

![AND-OR branch overview](complete-assets/9631fc2e7f73e3253356eb86050651258394786d3e1fa7a5877f83cfa7d574e0.png)

### Engineering information

- Duration: 36 s (calculated, assumed inputs)
- Cost: 0.1 EUR (calculated, assumed inputs)
- Energy: 0.002 kWh (calculated, assumed inputs)
- Material losses: 0 g (calculated)
- Reported productivity: 58 kg/h (assumed)
- Reported energy: 0.002 kWh (assumed)
- Mass balance: Balanced
- Calculated processing time: 36 s (calculated, assumed inputs)
- Cost breakdown: 0.1 EUR (calculated, assumed inputs)
- Mass discrepancy: 0 g (calculated, assumed inputs)
- Cost — fixed: 0.1 EUR (calculated, assumed inputs)
- Source: SYNTHETIC validation data; not a cable measurement
<a id="process-4"></a>

## Process 4 — Synthetic inner separation

OR alternative at Insulated conductors; not a consecutive operation after other alternatives.

Input Artifact: Insulated conductors

### Ordered instructions

1. Synthetic separate inner PVC and copper

### AND — jointly produced output Artifacts

- Copper fraction — Terminal; 270 g; Copper (270 g (assumed))
- Inner PVC fraction — Terminal; 310 g; PVC (310 g (assumed))

![AND-OR branch overview](complete-assets/9631fc2e7f73e3253356eb86050651258394786d3e1fa7a5877f83cfa7d574e0.png)

### Engineering information

- Duration: 36 s (calculated, assumed inputs)
- Cost: 0.1 EUR (calculated, assumed inputs)
- Energy: 0.002 kWh (calculated, assumed inputs)
- Material losses: 0 g (calculated)
- Reported productivity: 58 kg/h (assumed)
- Reported energy: 0.002 kWh (assumed)
- Mass balance: Balanced
- Calculated processing time: 36 s (calculated, assumed inputs)
- Cost breakdown: 0.1 EUR (calculated, assumed inputs)
- Mass discrepancy: 0 g (calculated, assumed inputs)
- Cost — fixed: 0.1 EUR (calculated, assumed inputs)
- Source: SYNTHETIC validation data; not a cable measurement
## Terminal Artifact summary

Terminal status alone does not establish recovery. All selected AND branches are included.
