# Stackup & Routing Notes — USB 2.0 HS Signal-Integrity Board

## Stackup (4-layer, 1.6 mm FR-4)
| Layer | Function |
|---|---|
| L1 | Signal — USB pair, controlled impedance |
| L2 | Solid GND plane (unbroken under the pair) |
| L3 | Power (VBUS / 3.3 V pours) |
| L4 | Signal — low-speed only |

## Differential pair
- Target: 90 Ω differential ±10%
- Geometry from fabricator stackup data; verified in Saturn PCB Toolkit (91 Ω predicted)
- Intra-pair skew < 5 mil (serpentine on the short leg); no vias in the pair; no plane splits crossed

## Rules applied
- 3W spacing to adjacent signals; pair kept symmetric through connector break-out and ESD array
- Length from connector to device matched to keep the pair in phase at 480 Mbps
