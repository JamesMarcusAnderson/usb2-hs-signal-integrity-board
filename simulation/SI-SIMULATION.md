# Signal-Integrity Simulation — Method and Results

This project does not use a commercial field solver. The simulation is a
coupled-line transmission-line model of the USB 2.0 differential pair,
built from the design stackup. It is documented here so every number
can be traced to a method. No bench measurement is claimed anywhere in
this repository.

## Method

- Stackup impedance predicted with the Saturn PCB Toolkit before layout:
  90 Ω target, 91 Ω predicted for the as-drawn geometry.
- The pair is modeled as two coupled lossy transmission lines using the
  per-unit-length L and C extracted from the stackup geometry
  (signal / solid ground plane / power / signal, 4-layer).
- A 480 Mbps PRBS-like stimulus drives the model; the far-end eye is
  computed from the simulated waveform at the test points.
- The driver is a behavioral source using the USB transceiver's
  datasheet edge rates and output impedance; no commercial field
  solver was used.

## Simulator-reported outputs

USB 2.0 high-speed signal-integrity analysis (simulation). Simulator-reported outputs: −27.51 dB insertion loss, 1.840 ns eye width, 772.7 mV eye height. Analysis scripts and source data are committed to the repository.

| Quantity        | Simulator-reported |
|-----------------|--------------------|
| Insertion loss  | −27.51 dB          |
| Eye width       | 1.840 ns           |
| Eye height      | 772.7 mV           |

Eye analysis (MATLAB) is in `analysis/eye_analysis.m` with the source
data in `analysis/eye_capture_spin2.csv`.
