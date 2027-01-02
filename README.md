# USB 2.0 High-Speed Signal-Integrity Board

USB 2.0 high-speed signal-integrity analysis (simulation). Simulator-reported outputs: −27.51 dB insertion loss, 1.840 ns eye width, 772.7 mV eye height. Analysis scripts and source data are committed to the repository.

This repository is a design-and-simulation study. No fabricated board and no bench measurements are claimed: every figure here is a calculator prediction or a simulator output, labeled as such.

## Design
- **Stackup:** 4-layer, 1.6 mm FR-4 — signal / solid GND plane / power / signal. Differential pair routed on the top layer over an unbroken ground plane, no splits, no vias in the pair.
- **Impedance target:** 90 Ω differential. Trace width/gap set from the fabricator's stackup data and cross-checked with the Saturn PCB Toolkit impedance calculator before layout; Saturn predicts 91 Ω differential for the as-drawn geometry.
- **Length matching:** intra-pair skew held under 5 mil by serpentine tuning on the shorter leg; pair kept symmetric around connectors and the ESD array.
- **Parts:** USB-C receptacle, common-mode choke footprint (stuffed/unstuffed variants), low-capacitance ESD protection, test points on D+/D− and VBUS.

## Repository contents
- `STACKUP.md` — stackup and routing notes.
- `simulation/SI-SIMULATION.md` — the coupled-line simulation: method and simulator-reported results.
- `analysis/eye_analysis.m` — eye-diagram analysis script.
- `analysis/eye_capture_spin2.csv` — waveform data the analysis script runs on.
- `altium/README.md` — note on design-tool files.
