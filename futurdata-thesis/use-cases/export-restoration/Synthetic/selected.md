# Separation Guide — SYNTHETIC engineering validation

Selected pathway: all AND outputs are included; dependency order is preserved.

## Starting Artifact

**Synthetic 1 kg cable**

- Mass: 1000 g (assumed)
- Materials: Copper (270 g (assumed)); PVC (730 g (assumed))

## Output Artifact inventory

| Artifact | Mass | Material | Role |
| --- | --- | --- | --- |
| PVC sheath | 420 g | PVC (420 g (assumed)) | Terminal |
| Copper fraction | 270 g | Copper (270 g (assumed)) | Terminal |
| Inner PVC fraction | 310 g | PVC (310 g (assumed)) | Terminal |

## Contents

- [Process 1 — Synthetic motor stripping](#process-1)
- [Process 2 — Synthetic inner separation](#process-2)

<a id="process-1"></a>

## Process 1 — Synthetic motor stripping

Input Artifact: Synthetic 1 kg cable

### Ordered instructions

1. Synthetic incision
2. Synthetic removal

### AND — jointly produced output Artifacts

- PVC sheath — Terminal; 420 g; PVC (420 g (assumed))
- Insulated conductors — Intermediate / continuing; 580 g; Copper (270 g (assumed)); PVC (310 g (assumed))
  Continue with: [Synthetic inner separation](#process-2)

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
<a id="process-2"></a>

## Process 2 — Synthetic inner separation

Input Artifact: Insulated conductors

### Ordered instructions

1. Synthetic separate inner PVC and copper

### AND — jointly produced output Artifacts

- Copper fraction — Terminal; 270 g; Copper (270 g (assumed))
- Inner PVC fraction — Terminal; 310 g; PVC (310 g (assumed))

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


### Selected pathway engineering summary

- Duration: 81 s (calculated, assumed inputs)
- Cost: 0.515 EUR (calculated, assumed inputs)
- Energy: 0.012 kWh (calculated, assumed inputs)
- Material losses: 0 g (calculated)
- Terminal mass: 1000 g (calculated, assumed inputs)
- Copper recovered: 270 g (calculated, assumed inputs)
- Copper yield: 100 % (calculated, assumed inputs)
- Copper fraction — Copper purity: 100 % (calculated, assumed inputs)
- PVC recovered: 730 g (calculated, assumed inputs)
- PVC yield: 100 % (calculated, assumed inputs)
- PVC sheath — PVC purity: 100 % (calculated, assumed inputs)
- Inner PVC fraction — PVC purity: 100 % (calculated, assumed inputs)
- Note: Duration is cumulative, not elapsed time; no parallel scheduling is assumed.
## Validation and scope

- Duration is cumulative, not elapsed time; no parallel scheduling is assumed.
