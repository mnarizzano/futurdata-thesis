# UC1_Three_Core_Cable

Export mode: pathway

## Project and analysis basis

Mode: pathway.
Dependency-aware Process levels; independent ties use stable occurrence identifiers, not canvas coordinates.
Calculated values preserve unknown, estimated and assumed inputs. Electricity emissions are not a full LCA.

| Field | Value |
| --- | --- |
| name | UC1_Three_Core_Cable |
| fixture | True |
| example_kind | source-based |
| recovery_pathway_complete | False |
| Provenance / source | UCI Cavo Tripolare.pdf |
| Provenance / uncertainty | Page 2 nested labels not reliably readable |
| Provenance / source_review | Scanned original pages 1-8 visually rechecked during Phase 8. |
| Provenance / downstream_uncertainty | Page 2 labels and arrows cannot be reliably transcribed; downstream recovery not claimed. |


## AND-OR separation tree overview

OR = choose one alternative Process. AND = every joint output Artifact. Nested branches retain distinct occurrences.

| Source | Relationship | Target |
| --- | --- | --- |
| H05VV-F 3G1.0 mm² three-core cable | OR | Motorized stripping |
| Motorized stripping | AND | PVC outer sheath |
| Motorized stripping | AND | Insulated copper conductors |


## Pathway analysis: Motorized separation pathway

Duration is cumulative, not elapsed time; no parallel scheduling is assumed.

| Metric | Value |
| --- | --- |
| pathway_id | route-motorized |
| name | Motorized separation pathway |
| membership / root_id | a-cable |
| membership / artifact_ids [1] | a-cable |
| membership / artifact_ids [2] | P2-sheath |
| membership / artifact_ids [3] | P2-conductors |
| membership / process_ids [1] | P2 |
| membership / connection_ids [1] | input-P2 |
| membership / connection_ids [2] | output-P2-sheath |
| membership / connection_ids [3] | output-P2-conductors |
| membership / terminal_ids [1] | P2-sheath |
| membership / terminal_ids [2] | P2-conductors |
| processes [1] / process_id | P2 |
| processes [1] / input_id | a-cable |
| processes [1] / output_ids [1] | P2-sheath |
| processes [1] / output_ids [2] | P2-conductors |
| processes [1] / balance / input | Unknown g (calculated, partial) |
| processes [1] / balance / input / Missing | H05VV-F 3G1.0 mm² three-core cable: input mass |
| processes [1] / balance / accounted | Unknown g (calculated, partial) |
| processes [1] / balance / accounted / Missing | PVC outer sheath: output mass |
| processes [1] / balance / accounted / Missing | Insulated copper conductors: output mass |
| processes [1] / balance / accounted / Missing | Motorized stripping: material losses not recorded |
| processes [1] / balance / discrepancy | Unknown g (calculated, partial) |
| processes [1] / balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: input mass |
| processes [1] / balance / discrepancy / Missing | PVC outer sheath: output mass |
| processes [1] / balance / discrepancy / Missing | Insulated copper conductors: output mass |
| processes [1] / balance / discrepancy / Missing | Motorized stripping: material losses not recorded |
| processes [1] / balance / status | Insufficient information |
| processes [1] / time / duration | Unknown s (calculated, partial) |
| processes [1] / time / duration / Missing | Instruction P2-A1 duration |
| processes [1] / time / duration / Missing | Instruction P2-A2 duration |
| processes [1] / time / duration / Missing | Instruction P2-A3 duration |
| processes [1] / time / duration / Missing | Instruction P2-A4 duration |
| processes [1] / time / duration / Missing | Instruction P2-A5 duration |
| processes [1] / time / duration / Missing | Motorized stripping: setup time |
| processes [1] / time / duration / Missing | Motorized stripping: waiting time |
| processes [1] / time / duration / Assumption | Instruction duration treated as one execution when repetitions are unrecorded |
| processes [1] / time / processing | Unknown s (calculated, estimated inputs, partial) |
| processes [1] / time / processing / Missing | Actual input Artifact mass |
| processes [1] / time / processing / Assumption | Input method: Reported source estimate |
| processes [1] / time / processing / Source | UCI Cavo Tripolare.pdf |
| processes [1] / time / reported_total | Unknown s (calculated, partial) |
| processes [1] / time / reported_total / Missing | Motorized stripping: reported total duration |
| processes [1] / time / instructions | Unknown s (calculated, partial) |
| processes [1] / time / instructions / Missing | Instruction P2-A1 duration |
| processes [1] / time / instructions / Missing | Instruction P2-A2 duration |
| processes [1] / time / instructions / Missing | Instruction P2-A3 duration |
| processes [1] / time / instructions / Missing | Instruction P2-A4 duration |
| processes [1] / time / instructions / Missing | Instruction P2-A5 duration |
| processes [1] / time / instructions / Assumption | Instruction duration treated as one execution when repetitions are unrecorded |
| processes [1] / time / setup | Unknown s (calculated, partial) |
| processes [1] / time / setup / Missing | Motorized stripping: setup time |
| processes [1] / time / waiting | Unknown s (calculated, partial) |
| processes [1] / time / waiting / Missing | Motorized stripping: waiting time |
| processes [1] / time / productivity | 22.2222 g/s (calculated, estimated inputs) |
| processes [1] / time / productivity / Assumption | Input method: Reported source estimate |
| processes [1] / time / productivity / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / total | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / total / Missing | Actual input Artifact mass |
| processes [1] / cost / total / Assumption | Per tonne of input cable |
| processes [1] / cost / total / Assumption | Reported total used separately from constituent breakdown |
| processes [1] / cost / total / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / reported | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / reported / Missing | Actual input Artifact mass |
| processes [1] / cost / reported / Assumption | Per tonne of input cable |
| processes [1] / cost / reported / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / breakdown | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / breakdown / Missing | Actual input Artifact mass |
| processes [1] / cost / breakdown / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / breakdown / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / discrepancy | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / discrepancy / Missing | Actual input Artifact mass |
| processes [1] / cost / discrepancy / Assumption | Per tonne of input cable |
| processes [1] / cost / discrepancy / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / discrepancy / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / entries [1] [1] | total |
| processes [1] / cost / entries [1] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / entries [1] [2] / Missing | Actual input Artifact mass |
| processes [1] / cost / entries [1] [2] / Assumption | Per tonne of input cable |
| processes [1] / cost / entries [1] [2] / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / entries [2] [1] | labor |
| processes [1] / cost / entries [2] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / entries [2] [2] / Missing | Actual input Artifact mass |
| processes [1] / cost / entries [2] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / entries [2] [2] / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / entries [3] [1] | consumables |
| processes [1] / cost / entries [3] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / entries [3] [2] / Missing | Actual input Artifact mass |
| processes [1] / cost / entries [3] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / entries [3] [2] / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / entries [4] [1] | energy |
| processes [1] / cost / entries [4] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / entries [4] [2] / Missing | Actual input Artifact mass |
| processes [1] / cost / entries [4] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / entries [4] [2] / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / entries [5] [1] | ordinary maintenance |
| processes [1] / cost / entries [5] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / entries [5] [2] / Missing | Actual input Artifact mass |
| processes [1] / cost / entries [5] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / entries [5] [2] / Source | UCI Cavo Tripolare.pdf |
| processes [1] / cost / entries [6] [1] | extraordinary maintenance |
| processes [1] / cost / entries [6] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| processes [1] / cost / entries [6] [2] / Missing | Actual input Artifact mass |
| processes [1] / cost / entries [6] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| processes [1] / cost / entries [6] [2] / Source | UCI Cavo Tripolare.pdf |
| processes [1] / energy | Unknown kWh (calculated, estimated inputs, partial) |
| processes [1] / energy / Missing | Actual input Artifact mass |
| processes [1] / energy / Source | Legacy reported range |
| processes [1] / environment / direct | Unknown kg CO2e (calculated, partial) |
| processes [1] / environment / direct / Missing | Direct emissions not recorded |
| processes [1] / environment / electricity_related | Unknown kg CO2e (calculated, partial) |
| processes [1] / environment / electricity_related / Missing | Explicit sourced and applicable electricity emission factor required |
| processes [1] / environment / warnings [1] | Electricity-related emissions are not total environmental impact or a complete LCA. |
| processes [1] / losses | Unknown g (calculated, partial) |
| processes [1] / losses / Missing | Motorized stripping: material losses not recorded |
| processes [1] / reported [1] [1] | Reported productivity |
| processes [1] / reported [1] [2] | 80 kg/h (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [2] [1] | Reported cost: total |
| processes [1] / reported [2] [2] | 415 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [3] [1] | Reported cost: labor |
| processes [1] / reported [3] [2] | 325 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [4] [1] | Reported cost: consumables |
| processes [1] / reported [4] [2] | 30 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [5] [1] | Reported cost: energy |
| processes [1] / reported [5] [2] | 5 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [6] [1] | Reported cost: ordinary maintenance |
| processes [1] / reported [6] [2] | 20 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [7] [1] | Reported cost: extraordinary maintenance |
| processes [1] / reported [7] [2] | 35 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [8] [1] | Reported energy |
| processes [1] / reported [8] [2] | Unknown kWh/t (reported; unknown); source: UCI Cavo Tripolare.pdf |
| processes [1] / reported [9] [1] | Reported total duration |
| processes [1] / reported [9] [2] | Unknown s (reported; unknown) |
| processes [1] / reported [10] [1] | Source discrepancy |
| processes [1] / reported [10] [2] | Reported values and calculation assumptions are retained without automatic reconciliation. Reported total costs are not additional cost categories to sum with the breakdown. The source narrative and tabulated energy-cost figures differ. |
| duration | Unknown s (calculated, partial) |
| duration / Missing | Instruction P2-A1 duration |
| duration / Missing | Instruction P2-A2 duration |
| duration / Missing | Instruction P2-A3 duration |
| duration / Missing | Instruction P2-A4 duration |
| duration / Missing | Instruction P2-A5 duration |
| duration / Missing | Motorized stripping: setup time |
| duration / Missing | Motorized stripping: waiting time |
| duration / Assumption | Instruction duration treated as one execution when repetitions are unrecorded |
| duration / Assumption | Cumulative duration; no parallel scheduling assumed |
| cost | Unknown EUR (calculated, estimated inputs, partial) |
| cost / Missing | Actual input Artifact mass |
| cost / Assumption | Per tonne of input cable |
| cost / Assumption | Reported total used separately from constituent breakdown |
| cost / Source | UCI Cavo Tripolare.pdf |
| energy | Unknown kWh (calculated, estimated inputs, partial) |
| energy / Missing | Actual input Artifact mass |
| energy / Source | Legacy reported range |
| losses | Unknown g (calculated, partial) |
| losses / Missing | Motorized stripping: material losses not recorded |
| direct_emissions | Unknown kg CO2e (calculated, partial) |
| direct_emissions / Missing | Direct emissions not recorded |
| electricity_emissions | Unknown kg CO2e (calculated, partial) |
| electricity_emissions / Missing | Explicit sourced and applicable electricity emission factor required |
| recovery / terminal_mass | Unknown g (calculated, partial) |
| recovery / terminal_mass / Missing | PVC outer sheath: terminal mass |
| recovery / terminal_mass / Missing | Insulated copper conductors: terminal mass |
| recovery / unidentified | Unknown g (calculated, partial) |
| recovery / unidentified / Missing | PVC outer sheath: unidentified mass |
| recovery / unidentified / Missing | Insulated copper conductors: unidentified mass |
| recovery / waste | 0 g (calculated) |
| recovery / waste / uncertainty | 0 g |
| recovery / materials [1] / material | Copper |
| recovery / materials [1] / recovered | 0 g (calculated) |
| recovery / materials [1] / recovered / uncertainty | 0 g |
| recovery / materials [1] / initial | Unknown g (calculated, partial) |
| recovery / materials [1] / initial / Missing | Initial Copper conductors |
| recovery / materials [1] / yield_percent | Unknown % (calculated, partial) |
| recovery / materials [1] / yield_percent / Missing | Initial Copper conductors |
| recovery / materials [2] / material | PVC |
| recovery / materials [2] / recovered | 0 g (calculated) |
| recovery / materials [2] / recovered / uncertainty | 0 g |
| recovery / materials [2] / initial | Unknown g (calculated, partial) |
| recovery / materials [2] / initial / Missing | Initial PVC internal insulation |
| recovery / materials [2] / initial / Missing | Initial PVC external sheath |
| recovery / materials [2] / yield_percent | Unknown % (calculated, partial) |
| recovery / materials [2] / yield_percent / Missing | Initial PVC internal insulation |
| recovery / materials [2] / yield_percent / Missing | Initial PVC external sheath |
| recovery / classifications [1] [1] | P2-sheath |
| recovery / classifications [1] [2] | unprocessed |
| recovery / classifications [2] [1] | P2-conductors |
| recovery / classifications [2] [2] | unprocessed |
| warnings [1] | Duration is cumulative, not elapsed time; no parallel scheduling is assumed. |


## Artifact: Insulated copper conductors

Occurrence: P2-conductors

| Property | Value |
| --- | --- |
| id | P2-conductors |
| name | Insulated copper conductors |
| artifact_type_id | Unknown |
| recovery_classification | unprocessed |
| mass / value | Unknown |
| mass / unit | g |
| mass / status | unknown |
| mass / method | Unknown |
| mass / uncertainty | Unknown |
| mass / origin | reported |
| mass / source | Unknown |
| mass / calculation_basis | Unknown |
| materials [1] / id | 8e2fe6a4-4046-49dd-b51a-eb225f0e5c03 |
| materials [1] / name | Copper |
| materials [1] / catalog_id | Unknown |
| materials [1] / category | Unknown |
| materials [1] / subcategory | Unknown |
| materials [1] / material_type | Unknown |
| materials [1] / identification_method | Unknown |
| materials [1] / classification_level | Unknown |
| materials [1] / mass / value | Unknown |
| materials [1] / mass / unit | g |
| materials [1] / mass / status | unknown |
| materials [1] / mass / method | Unknown |
| materials [1] / mass / uncertainty | Unknown |
| materials [1] / mass / origin | reported |
| materials [1] / mass / source | Unknown |
| materials [1] / mass / calculation_basis | Unknown |
| materials [2] / id | 46e0f246-38aa-4177-b78d-1cccf94cf21f |
| materials [2] / name | PVC |
| materials [2] / catalog_id | Unknown |
| materials [2] / category | Unknown |
| materials [2] / subcategory | Unknown |
| materials [2] / material_type | Unknown |
| materials [2] / identification_method | Unknown |
| materials [2] / classification_level | Unknown |
| materials [2] / mass / value | Unknown |
| materials [2] / mass / unit | g |
| materials [2] / mass / status | unknown |
| materials [2] / mass / method | Unknown |
| materials [2] / mass / uncertainty | Unknown |
| materials [2] / mass / origin | reported |
| materials [2] / mass / source | Unknown |
| materials [2] / mass / calculation_basis | Unknown |
| unidentified_material_mass / value | Unknown |
| unidentified_material_mass / unit | g |
| unidentified_material_mass / status | unknown |
| unidentified_material_mass / method | Unknown |
| unidentified_material_mass / uncertainty | Unknown |
| unidentified_material_mass / origin | reported |
| unidentified_material_mass / source | Unknown |
| unidentified_material_mass / calculation_basis | Unknown |
| physical / characteristics |  |
| physical / constituent_components |  |
| physical / assembly |  |
| physical / connections |  |
| physical / notes |  |
| color | Unknown |
| quantity | Unknown |
| brand | Unknown |
| model | Unknown |
| Material balance / artifact_id | P2-conductors |
| Material balance / mass | Unknown g (calculated, partial) |
| Material balance / mass / Missing | Insulated copper conductors: total mass |
| Material balance / identified | Unknown g (calculated, partial) |
| Material balance / identified / Missing | Insulated copper conductors: Copper mass |
| Material balance / identified / Missing | Insulated copper conductors: PVC mass |
| Material balance / unidentified | Unknown g (calculated, partial) |
| Material balance / unidentified / Missing | Insulated copper conductors: unidentified mass |
| Material balance / balance / input | Unknown g (calculated, partial) |
| Material balance / balance / input / Missing | Insulated copper conductors: total mass |
| Material balance / balance / accounted | Unknown g (calculated, partial) |
| Material balance / balance / accounted / Missing | Insulated copper conductors: Copper mass |
| Material balance / balance / accounted / Missing | Insulated copper conductors: PVC mass |
| Material balance / balance / accounted / Missing | Insulated copper conductors: unidentified mass |
| Material balance / balance / discrepancy | Unknown g (calculated, partial) |
| Material balance / balance / discrepancy / Missing | Insulated copper conductors: total mass |
| Material balance / balance / discrepancy / Missing | Insulated copper conductors: Copper mass |
| Material balance / balance / discrepancy / Missing | Insulated copper conductors: PVC mass |
| Material balance / balance / discrepancy / Missing | Insulated copper conductors: unidentified mass |
| Material balance / balance / status | Insufficient information |
| Material balance / balance / percentages [1] [1] | Copper |
| Material balance / balance / percentages [1] [2] | Unknown % (calculated, partial) |
| Material balance / balance / percentages [1] [2] / Missing | Insulated copper conductors: Copper mass |
| Material balance / balance / percentages [1] [2] / Missing | Insulated copper conductors: total mass |
| Material balance / balance / percentages [1] [2] / Missing | Insulated copper conductors: PVC mass |
| Material balance / balance / percentages [1] [2] / Missing | Insulated copper conductors: unidentified mass |
| Material balance / balance / percentages [2] [1] | PVC |
| Material balance / balance / percentages [2] [2] | Unknown % (calculated, partial) |
| Material balance / balance / percentages [2] [2] / Missing | Insulated copper conductors: PVC mass |
| Material balance / balance / percentages [2] [2] / Missing | Insulated copper conductors: total mass |
| Material balance / balance / percentages [2] [2] / Missing | Insulated copper conductors: Copper mass |
| Material balance / balance / percentages [2] [2] / Missing | Insulated copper conductors: unidentified mass |


## Artifact: PVC outer sheath

Occurrence: P2-sheath

| Property | Value |
| --- | --- |
| id | P2-sheath |
| name | PVC outer sheath |
| artifact_type_id | Unknown |
| recovery_classification | unprocessed |
| mass / value | Unknown |
| mass / unit | g |
| mass / status | unknown |
| mass / method | Unknown |
| mass / uncertainty | Unknown |
| mass / origin | reported |
| mass / source | Unknown |
| mass / calculation_basis | Unknown |
| materials [1] / id | cbbc65f0-6d35-4482-90db-1e0b1091d478 |
| materials [1] / name | PVC |
| materials [1] / catalog_id | Unknown |
| materials [1] / category | Unknown |
| materials [1] / subcategory | Unknown |
| materials [1] / material_type | Unknown |
| materials [1] / identification_method | Unknown |
| materials [1] / classification_level | Unknown |
| materials [1] / mass / value | Unknown |
| materials [1] / mass / unit | g |
| materials [1] / mass / status | unknown |
| materials [1] / mass / method | Unknown |
| materials [1] / mass / uncertainty | Unknown |
| materials [1] / mass / origin | reported |
| materials [1] / mass / source | Unknown |
| materials [1] / mass / calculation_basis | Unknown |
| unidentified_material_mass / value | Unknown |
| unidentified_material_mass / unit | g |
| unidentified_material_mass / status | unknown |
| unidentified_material_mass / method | Unknown |
| unidentified_material_mass / uncertainty | Unknown |
| unidentified_material_mass / origin | reported |
| unidentified_material_mass / source | Unknown |
| unidentified_material_mass / calculation_basis | Unknown |
| physical / characteristics |  |
| physical / constituent_components |  |
| physical / assembly |  |
| physical / connections |  |
| physical / notes |  |
| color | Unknown |
| quantity | Unknown |
| brand | Unknown |
| model | Unknown |
| Material balance / artifact_id | P2-sheath |
| Material balance / mass | Unknown g (calculated, partial) |
| Material balance / mass / Missing | PVC outer sheath: total mass |
| Material balance / identified | Unknown g (calculated, partial) |
| Material balance / identified / Missing | PVC outer sheath: PVC mass |
| Material balance / unidentified | Unknown g (calculated, partial) |
| Material balance / unidentified / Missing | PVC outer sheath: unidentified mass |
| Material balance / balance / input | Unknown g (calculated, partial) |
| Material balance / balance / input / Missing | PVC outer sheath: total mass |
| Material balance / balance / accounted | Unknown g (calculated, partial) |
| Material balance / balance / accounted / Missing | PVC outer sheath: PVC mass |
| Material balance / balance / accounted / Missing | PVC outer sheath: unidentified mass |
| Material balance / balance / discrepancy | Unknown g (calculated, partial) |
| Material balance / balance / discrepancy / Missing | PVC outer sheath: total mass |
| Material balance / balance / discrepancy / Missing | PVC outer sheath: PVC mass |
| Material balance / balance / discrepancy / Missing | PVC outer sheath: unidentified mass |
| Material balance / balance / status | Insufficient information |
| Material balance / balance / percentages [1] [1] | PVC |
| Material balance / balance / percentages [1] [2] | Unknown % (calculated, partial) |
| Material balance / balance / percentages [1] [2] / Missing | PVC outer sheath: PVC mass |
| Material balance / balance / percentages [1] [2] / Missing | PVC outer sheath: total mass |
| Material balance / balance / percentages [1] [2] / Missing | PVC outer sheath: unidentified mass |


## Artifact: H05VV-F 3G1.0 mm² three-core cable

Occurrence: a-cable

| Property | Value |
| --- | --- |
| id | a-cable |
| name | H05VV-F 3G1.0 mm² three-core cable |
| artifact_type_id | Unknown |
| recovery_classification | unprocessed |
| mass / value | Unknown |
| mass / unit | g |
| mass / status | unknown |
| mass / method | Unknown |
| mass / uncertainty | Unknown |
| mass / origin | reported |
| mass / source | Unknown |
| mass / calculation_basis | Unknown |
| materials [1] / id | e62b3ac3-2955-486a-b7bc-e7435684511a |
| materials [1] / name | Copper conductors |
| materials [1] / catalog_id | Unknown |
| materials [1] / category | Unknown |
| materials [1] / subcategory | Unknown |
| materials [1] / material_type | Copper |
| materials [1] / identification_method | Unknown |
| materials [1] / classification_level | Unknown |
| materials [1] / mass / value | Unknown |
| materials [1] / mass / unit | g |
| materials [1] / mass / status | unknown |
| materials [1] / mass / method | Unknown |
| materials [1] / mass / uncertainty | Unknown |
| materials [1] / mass / origin | reported |
| materials [1] / mass / source | Unknown |
| materials [1] / mass / calculation_basis | Unknown |
| materials [2] / id | 321efda9-36a3-419a-a8be-473f18454484 |
| materials [2] / name | PVC internal insulation |
| materials [2] / catalog_id | Unknown |
| materials [2] / category | Unknown |
| materials [2] / subcategory | Unknown |
| materials [2] / material_type | PVC |
| materials [2] / identification_method | Unknown |
| materials [2] / classification_level | Unknown |
| materials [2] / mass / value | Unknown |
| materials [2] / mass / unit | g |
| materials [2] / mass / status | unknown |
| materials [2] / mass / method | Unknown |
| materials [2] / mass / uncertainty | Unknown |
| materials [2] / mass / origin | reported |
| materials [2] / mass / source | Unknown |
| materials [2] / mass / calculation_basis | Unknown |
| materials [3] / id | c6bef677-3263-4ba1-838a-e61b6a8c9b28 |
| materials [3] / name | PVC external sheath |
| materials [3] / catalog_id | Unknown |
| materials [3] / category | Unknown |
| materials [3] / subcategory | Unknown |
| materials [3] / material_type | PVC |
| materials [3] / identification_method | Unknown |
| materials [3] / classification_level | Unknown |
| materials [3] / mass / value | Unknown |
| materials [3] / mass / unit | g |
| materials [3] / mass / status | unknown |
| materials [3] / mass / method | Unknown |
| materials [3] / mass / uncertainty | Unknown |
| materials [3] / mass / origin | reported |
| materials [3] / mass / source | Unknown |
| materials [3] / mass / calculation_basis | Unknown |
| unidentified_material_mass / value | Unknown |
| unidentified_material_mass / unit | g |
| unidentified_material_mass / status | unknown |
| unidentified_material_mass / method | Unknown |
| unidentified_material_mass / uncertainty | Unknown |
| unidentified_material_mass / origin | reported |
| unidentified_material_mass / source | Unknown |
| unidentified_material_mass / calculation_basis | Unknown |
| physical / characteristics |  |
| physical / constituent_components |  |
| physical / assembly |  |
| physical / connections |  |
| physical / notes |  |
| color | Unknown |
| quantity | Unknown |
| brand | Unknown |
| model | Unknown |
| Material balance / artifact_id | a-cable |
| Material balance / mass | Unknown g (calculated, partial) |
| Material balance / mass / Missing | H05VV-F 3G1.0 mm² three-core cable: total mass |
| Material balance / identified | Unknown g (calculated, partial) |
| Material balance / identified / Missing | H05VV-F 3G1.0 mm² three-core cable: Copper conductors mass |
| Material balance / identified / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC internal insulation mass |
| Material balance / identified / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC external sheath mass |
| Material balance / unidentified | Unknown g (calculated, partial) |
| Material balance / unidentified / Missing | H05VV-F 3G1.0 mm² three-core cable: unidentified mass |
| Material balance / balance / input | Unknown g (calculated, partial) |
| Material balance / balance / input / Missing | H05VV-F 3G1.0 mm² three-core cable: total mass |
| Material balance / balance / accounted | Unknown g (calculated, partial) |
| Material balance / balance / accounted / Missing | H05VV-F 3G1.0 mm² three-core cable: Copper conductors mass |
| Material balance / balance / accounted / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC internal insulation mass |
| Material balance / balance / accounted / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC external sheath mass |
| Material balance / balance / accounted / Missing | H05VV-F 3G1.0 mm² three-core cable: unidentified mass |
| Material balance / balance / discrepancy | Unknown g (calculated, partial) |
| Material balance / balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: total mass |
| Material balance / balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: Copper conductors mass |
| Material balance / balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC internal insulation mass |
| Material balance / balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC external sheath mass |
| Material balance / balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: unidentified mass |
| Material balance / balance / status | Insufficient information |
| Material balance / balance / percentages [1] [1] | Copper conductors |
| Material balance / balance / percentages [1] [2] | Unknown % (calculated, partial) |
| Material balance / balance / percentages [1] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: Copper conductors mass |
| Material balance / balance / percentages [1] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: total mass |
| Material balance / balance / percentages [1] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC internal insulation mass |
| Material balance / balance / percentages [1] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC external sheath mass |
| Material balance / balance / percentages [1] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: unidentified mass |
| Material balance / balance / percentages [2] [1] | PVC internal insulation |
| Material balance / balance / percentages [2] [2] | Unknown % (calculated, partial) |
| Material balance / balance / percentages [2] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC internal insulation mass |
| Material balance / balance / percentages [2] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: total mass |
| Material balance / balance / percentages [2] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: Copper conductors mass |
| Material balance / balance / percentages [2] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC external sheath mass |
| Material balance / balance / percentages [2] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: unidentified mass |
| Material balance / balance / percentages [3] [1] | PVC external sheath |
| Material balance / balance / percentages [3] [2] | Unknown % (calculated, partial) |
| Material balance / balance / percentages [3] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC external sheath mass |
| Material balance / balance / percentages [3] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: total mass |
| Material balance / balance / percentages [3] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: Copper conductors mass |
| Material balance / balance / percentages [3] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: PVC internal insulation mass |
| Material balance / balance / percentages [3] [2] / Missing | H05VV-F 3G1.0 mm² three-core cable: unidentified mass |


## Process: Motorized stripping

Process occurrence: P2
Starting Artifact: H05VV-F 3G1.0 mm² three-core cable
Starting Artifact occurrence: a-cable
Remove the outer sheath using a motorized cable stripping machine.
Purpose: Separate the outer sheath
Expected result: PVC sheath and insulated copper conductors


### Process resources, safety and conditions


| Property | Value |
| --- | --- |
| Resource [1] / kind | equipment |
| Resource [1] / reference / name | Motorized cable stripping machine with blade and feed rollers |
| Resource [1] / reference / catalog_id | Unknown |
| Resource [1] / quantity | Unknown |
| Resource [1] / notes | Source-described equipment, not a universal equipment prescription |
| Resource [2] / kind | equipment |
| Resource [2] / reference / name | Cable support/guide where required |
| Resource [2] / reference / catalog_id | Unknown |
| Resource [2] / quantity | Unknown |
| Resource [2] / notes | Source-described equipment, not a universal equipment prescription |
| Safety / risks [1] | Cuts, crushing and drawing-in at blade/rollers |
| Safety / risks [2] | Electrical risk |
| Safety / precautions [1] | Follow the equipment manufacturer's instructions and workplace risk assessment. |
| Safety / precautions [2] | Stop and isolate equipment before adjustment, cleaning or clearing a blockage where applicable. |
| Safety / ppe [1] | As defined by the laboratory/workplace risk assessment and equipment instructions. |
| Safety / preconditions [1] | Cable disconnected from its power source and verified not energized where applicable. |
| Safety / preconditions [2] | Cable and material compatible with the configured equipment. |
| Safety / preconditions [3] | Equipment stable and guards/required safeguards in place. |


### Instruction 1: Secure and inspect the machine, including the blade, rollers and guards.


| Property | Value |
| --- | --- |
| id | P2-A1 |
| target | Unknown |
| text | Secure and inspect the machine, including the blade, rollers and guards. |
| repetitions | Unknown |
| continue_when | Unknown |
| notes | Paraphrased from UCI Cavo Tripolare.pdf |
| duration / value | Unknown |
| duration / unit | s |
| duration / status | unknown |
| duration / method | Unknown |
| duration / uncertainty | Unknown |
| duration / origin | reported |
| duration / source | Unknown |
| duration / calculation_basis | Unknown |


### Instruction 2: Adjust roller opening and cutting depth for the cable diameter and sheath.


| Property | Value |
| --- | --- |
| id | P2-A2 |
| target | Unknown |
| text | Adjust roller opening and cutting depth for the cable diameter and sheath. |
| repetitions | Unknown |
| continue_when | Unknown |
| notes | Paraphrased from UCI Cavo Tripolare.pdf |
| duration / value | Unknown |
| duration / unit | s |
| duration / status | unknown |
| duration / method | Unknown |
| duration / uncertainty | Unknown |
| duration / origin | reported |
| duration / source | Unknown |
| duration / calculation_basis | Unknown |


### Instruction 3: Test a cable section and correct the adjustment if necessary.


| Property | Value |
| --- | --- |
| id | P2-A3 |
| target | Unknown |
| text | Test a cable section and correct the adjustment if necessary. |
| repetitions | Unknown |
| continue_when | Unknown |
| notes | Paraphrased from UCI Cavo Tripolare.pdf |
| duration / value | Unknown |
| duration / unit | s |
| duration / status | unknown |
| duration / method | Unknown |
| duration / uncertainty | Unknown |
| duration / origin | reported |
| duration / source | Unknown |
| duration / calculation_basis | Unknown |


### Instruction 4: Feed the cable and start motorized advance, keeping hands away from the intake.


| Property | Value |
| --- | --- |
| id | P2-A4 |
| target | Unknown |
| text | Feed the cable and start motorized advance, keeping hands away from the intake. |
| repetitions | Unknown |
| continue_when | Unknown |
| notes | Paraphrased from UCI Cavo Tripolare.pdf |
| duration / value | Unknown |
| duration / unit | s |
| duration / status | unknown |
| duration / method | Unknown |
| duration / uncertainty | Unknown |
| duration / origin | reported |
| duration / source | Unknown |
| duration / calculation_basis | Unknown |


### Instruction 5: Verify that only the sheath was cut and internal conductors were not damaged.


| Property | Value |
| --- | --- |
| id | P2-A5 |
| target | Unknown |
| text | Verify that only the sheath was cut and internal conductors were not damaged. |
| repetitions | Unknown |
| continue_when | Unknown |
| notes | Paraphrased from UCI Cavo Tripolare.pdf |
| duration / value | Unknown |
| duration / unit | s |
| duration / status | unknown |
| duration / method | Unknown |
| duration / uncertainty | Unknown |
| duration / origin | reported |
| duration / source | Unknown |
| duration / calculation_basis | Unknown |


### AND joint outputs

All outputs are jointly produced; every continuing branch is preserved.

| Artifact | Occurrence | Mass | Role | Classification |
| --- | --- | --- | --- | --- |
| PVC outer sheath | P2-sheath | Unknown g | Terminal Artifact | unprocessed |
| Insulated copper conductors | P2-conductors | Unknown g | Terminal Artifact | unprocessed |


### Process engineering results


| Metric | Value |
| --- | --- |
| process_id | P2 |
| input_id | a-cable |
| output_ids [1] | P2-sheath |
| output_ids [2] | P2-conductors |
| balance / input | Unknown g (calculated, partial) |
| balance / input / Missing | H05VV-F 3G1.0 mm² three-core cable: input mass |
| balance / accounted | Unknown g (calculated, partial) |
| balance / accounted / Missing | PVC outer sheath: output mass |
| balance / accounted / Missing | Insulated copper conductors: output mass |
| balance / accounted / Missing | Motorized stripping: material losses not recorded |
| balance / discrepancy | Unknown g (calculated, partial) |
| balance / discrepancy / Missing | H05VV-F 3G1.0 mm² three-core cable: input mass |
| balance / discrepancy / Missing | PVC outer sheath: output mass |
| balance / discrepancy / Missing | Insulated copper conductors: output mass |
| balance / discrepancy / Missing | Motorized stripping: material losses not recorded |
| balance / status | Insufficient information |
| time / duration | Unknown s (calculated, partial) |
| time / duration / Missing | Instruction P2-A1 duration |
| time / duration / Missing | Instruction P2-A2 duration |
| time / duration / Missing | Instruction P2-A3 duration |
| time / duration / Missing | Instruction P2-A4 duration |
| time / duration / Missing | Instruction P2-A5 duration |
| time / duration / Missing | Motorized stripping: setup time |
| time / duration / Missing | Motorized stripping: waiting time |
| time / duration / Assumption | Instruction duration treated as one execution when repetitions are unrecorded |
| time / processing | Unknown s (calculated, estimated inputs, partial) |
| time / processing / Missing | Actual input Artifact mass |
| time / processing / Assumption | Input method: Reported source estimate |
| time / processing / Source | UCI Cavo Tripolare.pdf |
| time / reported_total | Unknown s (calculated, partial) |
| time / reported_total / Missing | Motorized stripping: reported total duration |
| time / instructions | Unknown s (calculated, partial) |
| time / instructions / Missing | Instruction P2-A1 duration |
| time / instructions / Missing | Instruction P2-A2 duration |
| time / instructions / Missing | Instruction P2-A3 duration |
| time / instructions / Missing | Instruction P2-A4 duration |
| time / instructions / Missing | Instruction P2-A5 duration |
| time / instructions / Assumption | Instruction duration treated as one execution when repetitions are unrecorded |
| time / setup | Unknown s (calculated, partial) |
| time / setup / Missing | Motorized stripping: setup time |
| time / waiting | Unknown s (calculated, partial) |
| time / waiting / Missing | Motorized stripping: waiting time |
| time / productivity | 22.2222 g/s (calculated, estimated inputs) |
| time / productivity / Assumption | Input method: Reported source estimate |
| time / productivity / Source | UCI Cavo Tripolare.pdf |
| cost / total | Unknown EUR (calculated, estimated inputs, partial) |
| cost / total / Missing | Actual input Artifact mass |
| cost / total / Assumption | Per tonne of input cable |
| cost / total / Assumption | Reported total used separately from constituent breakdown |
| cost / total / Source | UCI Cavo Tripolare.pdf |
| cost / reported | Unknown EUR (calculated, estimated inputs, partial) |
| cost / reported / Missing | Actual input Artifact mass |
| cost / reported / Assumption | Per tonne of input cable |
| cost / reported / Source | UCI Cavo Tripolare.pdf |
| cost / breakdown | Unknown EUR (calculated, estimated inputs, partial) |
| cost / breakdown / Missing | Actual input Artifact mass |
| cost / breakdown / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / breakdown / Source | UCI Cavo Tripolare.pdf |
| cost / discrepancy | Unknown EUR (calculated, estimated inputs, partial) |
| cost / discrepancy / Missing | Actual input Artifact mass |
| cost / discrepancy / Assumption | Per tonne of input cable |
| cost / discrepancy / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / discrepancy / Source | UCI Cavo Tripolare.pdf |
| cost / entries [1] [1] | total |
| cost / entries [1] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| cost / entries [1] [2] / Missing | Actual input Artifact mass |
| cost / entries [1] [2] / Assumption | Per tonne of input cable |
| cost / entries [1] [2] / Source | UCI Cavo Tripolare.pdf |
| cost / entries [2] [1] | labor |
| cost / entries [2] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| cost / entries [2] [2] / Missing | Actual input Artifact mass |
| cost / entries [2] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / entries [2] [2] / Source | UCI Cavo Tripolare.pdf |
| cost / entries [3] [1] | consumables |
| cost / entries [3] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| cost / entries [3] [2] / Missing | Actual input Artifact mass |
| cost / entries [3] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / entries [3] [2] / Source | UCI Cavo Tripolare.pdf |
| cost / entries [4] [1] | energy |
| cost / entries [4] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| cost / entries [4] [2] / Missing | Actual input Artifact mass |
| cost / entries [4] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / entries [4] [2] / Source | UCI Cavo Tripolare.pdf |
| cost / entries [5] [1] | ordinary maintenance |
| cost / entries [5] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| cost / entries [5] [2] / Missing | Actual input Artifact mass |
| cost / entries [5] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / entries [5] [2] / Source | UCI Cavo Tripolare.pdf |
| cost / entries [6] [1] | extraordinary maintenance |
| cost / entries [6] [2] | Unknown EUR (calculated, estimated inputs, partial) |
| cost / entries [6] [2] / Missing | Actual input Artifact mass |
| cost / entries [6] [2] / Assumption | Reported category cost per tonne of input cable; total is a separate reported value |
| cost / entries [6] [2] / Source | UCI Cavo Tripolare.pdf |
| energy | Unknown kWh (calculated, estimated inputs, partial) |
| energy / Missing | Actual input Artifact mass |
| energy / Source | Legacy reported range |
| environment / direct | Unknown kg CO2e (calculated, partial) |
| environment / direct / Missing | Direct emissions not recorded |
| environment / electricity_related | Unknown kg CO2e (calculated, partial) |
| environment / electricity_related / Missing | Explicit sourced and applicable electricity emission factor required |
| environment / warnings [1] | Electricity-related emissions are not total environmental impact or a complete LCA. |
| losses | Unknown g (calculated, partial) |
| losses / Missing | Motorized stripping: material losses not recorded |
| reported [1] [1] | Reported productivity |
| reported [1] [2] | 80 kg/h (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [2] [1] | Reported cost: total |
| reported [2] [2] | 415 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [3] [1] | Reported cost: labor |
| reported [3] [2] | 325 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [4] [1] | Reported cost: consumables |
| reported [4] [2] | 30 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [5] [1] | Reported cost: energy |
| reported [5] [2] | 5 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [6] [1] | Reported cost: ordinary maintenance |
| reported [6] [2] | 20 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [7] [1] | Reported cost: extraordinary maintenance |
| reported [7] [2] | 35 EUR/t (reported; estimated); source: UCI Cavo Tripolare.pdf |
| reported [8] [1] | Reported energy |
| reported [8] [2] | Unknown kWh/t (reported; unknown); source: UCI Cavo Tripolare.pdf |
| reported [9] [1] | Reported total duration |
| reported [9] [2] | Unknown s (reported; unknown) |
| reported [10] [1] | Source discrepancy |
| reported [10] [2] | Reported values and calculation assumptions are retained without automatic reconciliation. Reported total costs are not additional cost categories to sum with the breakdown. The source narrative and tabulated energy-cost figures differ. |


### Reported Process data and sources


| Property | Value |
| --- | --- |
| id | P2 |
| code | P2 |
| execution_order | Unknown |
| name | Motorized stripping |
| version | Unknown |
| method | motorized |
| description | Remove the outer sheath using a motorized cable stripping machine. |
| purpose | Separate the outer sheath |
| expected_result | PVC sheath and insulated copper conductors |
| instructions [1] / id | P2-A1 |
| instructions [1] / target | Unknown |
| instructions [1] / text | Secure and inspect the machine, including the blade, rollers and guards. |
| instructions [1] / repetitions | Unknown |
| instructions [1] / continue_when | Unknown |
| instructions [1] / notes | Paraphrased from UCI Cavo Tripolare.pdf |
| instructions [1] / duration / value | Unknown |
| instructions [1] / duration / unit | s |
| instructions [1] / duration / status | unknown |
| instructions [1] / duration / method | Unknown |
| instructions [1] / duration / uncertainty | Unknown |
| instructions [1] / duration / origin | reported |
| instructions [1] / duration / source | Unknown |
| instructions [1] / duration / calculation_basis | Unknown |
| instructions [2] / id | P2-A2 |
| instructions [2] / target | Unknown |
| instructions [2] / text | Adjust roller opening and cutting depth for the cable diameter and sheath. |
| instructions [2] / repetitions | Unknown |
| instructions [2] / continue_when | Unknown |
| instructions [2] / notes | Paraphrased from UCI Cavo Tripolare.pdf |
| instructions [2] / duration / value | Unknown |
| instructions [2] / duration / unit | s |
| instructions [2] / duration / status | unknown |
| instructions [2] / duration / method | Unknown |
| instructions [2] / duration / uncertainty | Unknown |
| instructions [2] / duration / origin | reported |
| instructions [2] / duration / source | Unknown |
| instructions [2] / duration / calculation_basis | Unknown |
| instructions [3] / id | P2-A3 |
| instructions [3] / target | Unknown |
| instructions [3] / text | Test a cable section and correct the adjustment if necessary. |
| instructions [3] / repetitions | Unknown |
| instructions [3] / continue_when | Unknown |
| instructions [3] / notes | Paraphrased from UCI Cavo Tripolare.pdf |
| instructions [3] / duration / value | Unknown |
| instructions [3] / duration / unit | s |
| instructions [3] / duration / status | unknown |
| instructions [3] / duration / method | Unknown |
| instructions [3] / duration / uncertainty | Unknown |
| instructions [3] / duration / origin | reported |
| instructions [3] / duration / source | Unknown |
| instructions [3] / duration / calculation_basis | Unknown |
| instructions [4] / id | P2-A4 |
| instructions [4] / target | Unknown |
| instructions [4] / text | Feed the cable and start motorized advance, keeping hands away from the intake. |
| instructions [4] / repetitions | Unknown |
| instructions [4] / continue_when | Unknown |
| instructions [4] / notes | Paraphrased from UCI Cavo Tripolare.pdf |
| instructions [4] / duration / value | Unknown |
| instructions [4] / duration / unit | s |
| instructions [4] / duration / status | unknown |
| instructions [4] / duration / method | Unknown |
| instructions [4] / duration / uncertainty | Unknown |
| instructions [4] / duration / origin | reported |
| instructions [4] / duration / source | Unknown |
| instructions [4] / duration / calculation_basis | Unknown |
| instructions [5] / id | P2-A5 |
| instructions [5] / target | Unknown |
| instructions [5] / text | Verify that only the sheath was cut and internal conductors were not damaged. |
| instructions [5] / repetitions | Unknown |
| instructions [5] / continue_when | Unknown |
| instructions [5] / notes | Paraphrased from UCI Cavo Tripolare.pdf |
| instructions [5] / duration / value | Unknown |
| instructions [5] / duration / unit | s |
| instructions [5] / duration / status | unknown |
| instructions [5] / duration / method | Unknown |
| instructions [5] / duration / uncertainty | Unknown |
| instructions [5] / duration / origin | reported |
| instructions [5] / duration / source | Unknown |
| instructions [5] / duration / calculation_basis | Unknown |
| resources [1] / kind | equipment |
| resources [1] / reference / name | Motorized cable stripping machine with blade and feed rollers |
| resources [1] / reference / catalog_id | Unknown |
| resources [1] / quantity | Unknown |
| resources [1] / notes | Source-described equipment, not a universal equipment prescription |
| resources [2] / kind | equipment |
| resources [2] / reference / name | Cable support/guide where required |
| resources [2] / reference / catalog_id | Unknown |
| resources [2] / quantity | Unknown |
| resources [2] / notes | Source-described equipment, not a universal equipment prescription |
| timing / total / value | Unknown |
| timing / total / unit | s |
| timing / total / status | unknown |
| timing / total / method | Unknown |
| timing / total / uncertainty | Unknown |
| timing / total / origin | reported |
| timing / total / source | Unknown |
| timing / total / calculation_basis | Unknown |
| timing / effective / value | Unknown |
| timing / effective / unit | s |
| timing / effective / status | unknown |
| timing / effective / method | Unknown |
| timing / effective / uncertainty | Unknown |
| timing / effective / origin | reported |
| timing / effective / source | Unknown |
| timing / effective / calculation_basis | Unknown |
| timing / waiting / value | Unknown |
| timing / waiting / unit | s |
| timing / waiting / status | unknown |
| timing / waiting / method | Unknown |
| timing / waiting / uncertainty | Unknown |
| timing / waiting / origin | reported |
| timing / waiting / source | Unknown |
| timing / waiting / calculation_basis | Unknown |
| productivity [1] / value | 80 |
| productivity [1] / unit | kg/h |
| productivity [1] / status | estimated |
| productivity [1] / method | Reported source estimate |
| productivity [1] / uncertainty | Unknown |
| productivity [1] / origin | reported |
| productivity [1] / source | UCI Cavo Tripolare.pdf |
| productivity [1] / calculation_basis | Unknown |
| energy [1] / value | Unknown |
| energy [1] / unit | kWh/t |
| energy [1] / status | unknown |
| energy [1] / method | Reported range 6-12 kWh/t, not a single measured value |
| energy [1] / uncertainty | Unknown |
| energy [1] / origin | reported |
| energy [1] / source | UCI Cavo Tripolare.pdf |
| energy [1] / calculation_basis | Unknown |
| safety / risks [1] | Cuts, crushing and drawing-in at blade/rollers |
| safety / risks [2] | Electrical risk |
| safety / precautions [1] | Follow the equipment manufacturer's instructions and workplace risk assessment. |
| safety / precautions [2] | Stop and isolate equipment before adjustment, cleaning or clearing a blockage where applicable. |
| safety / ppe [1] | As defined by the laboratory/workplace risk assessment and equipment instructions. |
| safety / preconditions [1] | Cable disconnected from its power source and verified not energized where applicable. |
| safety / preconditions [2] | Cable and material compatible with the configured equipment. |
| safety / preconditions [3] | Equipment stable and guards/required safeguards in place. |
| costs [1] / category | total |
| costs [1] / basis | Unknown |
| costs [1] / amount / value | 415 |
| costs [1] / amount / unit | EUR/t |
| costs [1] / amount / status | estimated |
| costs [1] / amount / method | Unknown |
| costs [1] / amount / uncertainty | Unknown |
| costs [1] / amount / origin | reported |
| costs [1] / amount / source | UCI Cavo Tripolare.pdf |
| costs [1] / amount / calculation_basis | Per tonne of input cable |
| costs [2] / category | labor |
| costs [2] / basis | Unknown |
| costs [2] / amount / value | 325 |
| costs [2] / amount / unit | EUR/t |
| costs [2] / amount / status | estimated |
| costs [2] / amount / method | Unknown |
| costs [2] / amount / uncertainty | Unknown |
| costs [2] / amount / origin | reported |
| costs [2] / amount / source | UCI Cavo Tripolare.pdf |
| costs [2] / amount / calculation_basis | Reported category cost per tonne of input cable; total is a separate reported value |
| costs [3] / category | consumables |
| costs [3] / basis | Unknown |
| costs [3] / amount / value | 30 |
| costs [3] / amount / unit | EUR/t |
| costs [3] / amount / status | estimated |
| costs [3] / amount / method | Unknown |
| costs [3] / amount / uncertainty | Unknown |
| costs [3] / amount / origin | reported |
| costs [3] / amount / source | UCI Cavo Tripolare.pdf |
| costs [3] / amount / calculation_basis | Reported category cost per tonne of input cable; total is a separate reported value |
| costs [4] / category | energy |
| costs [4] / basis | Unknown |
| costs [4] / amount / value | 5 |
| costs [4] / amount / unit | EUR/t |
| costs [4] / amount / status | estimated |
| costs [4] / amount / method | Unknown |
| costs [4] / amount / uncertainty | Unknown |
| costs [4] / amount / origin | reported |
| costs [4] / amount / source | UCI Cavo Tripolare.pdf |
| costs [4] / amount / calculation_basis | Reported category cost per tonne of input cable; total is a separate reported value |
| costs [5] / category | ordinary maintenance |
| costs [5] / basis | Unknown |
| costs [5] / amount / value | 20 |
| costs [5] / amount / unit | EUR/t |
| costs [5] / amount / status | estimated |
| costs [5] / amount / method | Unknown |
| costs [5] / amount / uncertainty | Unknown |
| costs [5] / amount / origin | reported |
| costs [5] / amount / source | UCI Cavo Tripolare.pdf |
| costs [5] / amount / calculation_basis | Reported category cost per tonne of input cable; total is a separate reported value |
| costs [6] / category | extraordinary maintenance |
| costs [6] / basis | Unknown |
| costs [6] / amount / value | 35 |
| costs [6] / amount / unit | EUR/t |
| costs [6] / amount / status | estimated |
| costs [6] / amount / method | Unknown |
| costs [6] / amount / uncertainty | Unknown |
| costs [6] / amount / origin | reported |
| costs [6] / amount / source | UCI Cavo Tripolare.pdf |
| costs [6] / amount / calculation_basis | Reported category cost per tonne of input cable; total is a separate reported value |
| analysis / setup / value | Unknown |
| analysis / setup / unit | s |
| analysis / setup / status | unknown |
| analysis / setup / method | Unknown |
| analysis / setup / uncertainty | Unknown |
| analysis / setup / origin | reported |
| analysis / setup / source | Unknown |
| analysis / setup / calculation_basis | Unknown |
| analysis / batch_mass / value | Unknown |
| analysis / batch_mass / unit | g |
| analysis / batch_mass / status | unknown |
| analysis / batch_mass / method | Unknown |
| analysis / batch_mass / uncertainty | Unknown |
| analysis / batch_mass / origin | reported |
| analysis / batch_mass / source | Unknown |
| analysis / batch_mass / calculation_basis | Unknown |
| analysis / batch_constrained | Unknown |
| analysis / power / value | Unknown |
| analysis / power / unit | W |
| analysis / power / status | unknown |
| analysis / power / method | Unknown |
| analysis / power / uncertainty | Unknown |
| analysis / power / origin | reported |
| analysis / power / source | Unknown |
| analysis / power / calculation_basis | Unknown |
| analysis / energy_range | Unknown |
| analysis / energy_method | Unknown |
| analysis / energy_carrier | electricity |
| analysis / electricity_factor | Unknown |
| analysis / cost_breakdown_complete | True |
| environment / calculation_method | Unknown |
| environment / notes | Unknown |
| mass_losses | Unknown |
| extensions / source_pages [1] | 6 |
| extensions / source_pages [2] | 7 |
| extensions / source_discrepancies | Reported values and calculation assumptions are retained without automatic reconciliation. Reported total costs are not additional cost categories to sum with the breakdown. The source narrative and tabulated energy-cost figures differ. |
| extensions / reported_energy_range / lower | 6 |
| extensions / reported_energy_range / upper | 12 |
| extensions / reported_energy_range / unit | kWh/t |
| extensions / source_review | UCI Cavo Tripolare.pdf pages [6, 7] |


## Validation, missing information and limitations

The modeled pathway stops after initial operations; complete material recovery is not represented.
Duration is cumulative, not elapsed time; no parallel scheduling is assumed.


## Source references and assumptions

No missing engineering measurement is replaced with zero. No automatic pathway ranking. Source values remain distinct from calculated values.

| Property | Value |
| --- | --- |
| source | UCI Cavo Tripolare.pdf |
| uncertainty | Page 2 nested labels not reliably readable |
| source_review | Scanned original pages 1-8 visually rechecked during Phase 8. |
| downstream_uncertainty | Page 2 labels and arrows cannot be reliably transcribed; downstream recovery not claimed. |

