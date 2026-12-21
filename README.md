<p align="center">
  <img src="docs/img/exploded.png" alt="Stillpoint exploded view: lid, board and enclosure with its radome" width="760">
</p>

<h1 align="center">Stillpoint</h1>

<p align="center">
  <b>A privacy-first ceiling sensor that counts people, knows their posture and reports falls,<br>
  using a 60 GHz radar instead of a camera.</b>
</p>

> **Status: design complete, not fabricated (yet). Closed in December 2026.** No board has been fabricated yet and nothing has been tested with people in a room. Every figure below comes from the design, the simulator, the C-versus-Python checks or the linker; the EFR32MG26 port builds against the Silicon Labs SDK and, without Matter, fits the module (311.1 KiB of 512 KiB of RAM). [docs/status.md](docs/status.md) lists what is verified, what is only estimated, the open risks, and what it would take to build and test it, in order.

<p align="center">
  <a href="https://github.com/techmiguel/stillpoint/actions/workflows/ci.yml"><img src="https://github.com/techmiguel/stillpoint/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CERN--OHL--S--2.0-blue" alt="License: CERN-OHL-S-2.0"></a>
  <a href="https://github.com/techmiguel/stillpoint/releases"><img src="https://img.shields.io/github/v/release/techmiguel/stillpoint?include_prereleases" alt="Release"></a>
</p>

<p align="center"><a href="https://techmiguel.github.io/projects/stillpoint/"><b>Project page →</b></a></p>

- **Sees the room, never the person.** No camera, no microphone. A 60 GHz FMCW radar
  (Infineon BGT60TR13C) measures where people are and how they move.
- **Designed to find people who are perfectly still**, by the movement of their chest as they
  breathe, so someone sitting or lying quietly does not "disappear".
- **Designed to count people, track position and posture, and report falls**, all from one stream:
  no modes to switch between.
- **Designed to run entirely on the device** (Silicon Labs MGM260P / EFR32MG26) and report over
  **Matter on Thread** with standard clusters: no cloud, no account, works with Home
  Assistant.
- **Open hardware**: KiCad schematic and 4-layer Ø60 mm board, FreeCAD enclosure, C
  firmware and the Python reference it is tested against.

> **Not a medical device.** A fall alert is a notification, never the only safety measure
> for a person.

## The board

| Top (ceiling side) | Bottom (radar, faces the floor) |
|---|---|
| ![Stillpoint board, top](docs/img/board_top.png) | ![Stillpoint board, bottom](docs/img/board_bottom.png) |

| | |
|---|---|
| Size | Ø60 mm round, 4 layers, 1.6 mm, ENIG, JLCPCB standard process |
| Radar | BGT60TR13C on the bottom face, 0.5 mm-pitch BGA, antennas in package |
| Radio + CPU | MGM260P module (Cortex-M33 + MVP accelerator, Matter/Thread/BLE) at the board edge with its antenna keep-out |
| Power | USB-C, 3.3 V LDO, 7 µVrms 1.8 V LDO for the radar, one π filter per radar supply domain |
| Extras | CP2102N USB console, RGB status LED, setup/reset buttons, Tag-Connect SWD, 14 test points |

Layout highlights:

- **Radar ground done by the book.** Solid ground on L2, a ground island on L3 right under
  the chip, nothing but ground vias inside the ball ring, and a custom DRC rule that keeps
  every other net off the inner layers under the radar.
- **Every radar supply is a straight lane** from its ball through 100 nF → 1 µF → 10 µF to
  its ferrite, with the smallest capacitor closest to the ball (Infineon's reference
  filter).
- **No crossing radar lines.** The radar signals leave the MCU from the pad row that faces
  the level translators, and the two translators are split over both faces to match the
  radar's ball order.

Fabrication files (Gerber, drill, BOM and CPL for JLCPCB, schematic PDF, STEP) are in
[`hardware/fabrication/`](hardware/fabrication) and attached to the
[rev A release](https://github.com/techmiguel/stillpoint/releases/tag/rev-a); the board has
not changed since that release. Full design notes: [docs/hardware.md](docs/hardware.md).
Before ordering, read the steps in [docs/status.md](docs/status.md#what-it-would-take-to-build-and-test-it-in-order):
the board is meant to be ordered only after the chain has been validated on the evaluation kits.

## The enclosure

A Ø65 mm, 24 mm tall ceiling puck on a Ø77 mm ceiling plate, 3D-printed in natural PETG.
The bottom of the shell is the radome: a flat slab half a wavelength thick inside the
plastic (1.48 mm for an assumed εr of 2.8), so the 60 GHz signal should pass through with
about 0.15 dB of loss (calculated, not measured), and
the radar's antennas sit one wavelength (4.95 mm) above it. The board rests on three supports and the lid clamps it
with three posts at the same angles; the USB-C cable leaves through the lid, against the
ceiling. Print files: [`enclosure.stl`](mechanical/cad/enclosure.stl),
[`lid.stl`](mechanical/cad/lid.stl) and a stepped
[`radome_coupon.stl`](mechanical/cad/radome_coupon.stl) to find the right radome thickness
for the filament used (STEP files next to them).

The FreeCAD model ([`mechanical/enclosure.py`](mechanical/enclosure.py)) loads the real
board STEP and checks that nothing touches the shell, the lid or the radome, and that no
plastic sits in the antennas' ±60° field of view.

![Enclosure section, radome transmission and parts](docs/img/mechanics.png)

## How it works

```
ADC (3 RX × 32 chirps × 128 samples, 10 Hz)
  → range FFT ─┬─ motion path: MTI + Doppler + CFAR + angle   (people who move)
               └─ micro-motion path: 10 s of phase, breathing  (people who are still)
  → 3D detections → tracks with room logic (doors, occlusion, ghosts)
  → 66-byte feature record per track (the contract)
  → int8 CNN (16 KB, 15,984 B) every 0.5 s → fail-safe decision → Matter
```

The fixes for the classic failures of commercial radar sensors are regression tests, run today on simulated rooms:

| Scenario (simulated) | What the sensor is designed to do |
|---|---|
| A person sits still and someone walks in front of them | the hidden person is kept as *occluded*, never dropped |
| An empty room with a fan running | the fan is learned as an interferer and not counted |
| Someone walks next to a mirror | the mirror ghost is recognised as multipath |
| A fall | suspected by the model or by a fast drop to the floor, confirmed after 4 s still on the floor; if it cannot be verified it is reported as *uncertain*, never silenced ([plot](docs/img/fall_events.png)) |

![occlusion scenario](docs/img/scenario_occlusion.png)

The C firmware is checked frame by frame against the Python reference: same counts,
≥ 99 % identical quantized features, and identical postures, fall decisions and alarm
times ([plot](docs/img/app_c_vs_python.png)).

## Repository

| Folder | What is in it |
|---|---|
| [`hardware/`](hardware) | KiCad 10 schematic and board, custom library, [fabrication files](hardware/fabrication) |
| [`mechanical/`](mechanical) | FreeCAD enclosure script with its interference checks, [print and STEP files](mechanical/cad) |
| [`firmware/`](firmware) | portable C (DSP, tracking, int8 inference, decision) with its tests, and the [EFR32MG26 port](firmware/port/efr32mg26) |
| [`ml/`](ml) | Python reference (FMCW simulator, DSP, tracker, classifier, decision), training and C-versus-Python comparisons |
| [`contracts/`](contracts) | the 66-byte feature record shared by the DSP, the model and the firmware |
| [`bench/`](bench) | annotation and acceptance report for the test bench (not yet used on real data) |
| [`verification/pcb/`](verification/pcb) | kicad-verify configuration: requirements, pin maps, waivers with reasons, sign-offs |
| [`tools/`](tools) | code generators, fabrication export, renders, PCB build scripts, diagnostics |
| [`docs/`](docs/README.md) | requirements, architecture, hardware, Matter model, data protocol, bench, status |

## Reproduce the results

Every figure and generated file in the repository comes from a script in it. CI runs the
first four rows (the board checks when the board or its checks change) and
`python tools/check_repo.py`, which checks every link in the docs and that the Gerber zip
matches the Gerber folder.

| Result | Command | Needs |
|---|---|---|
| C firmware tests (golden records, int8 inference, decision vectors) | `make -C firmware test` | gcc or clang |
| Python reference tests and C ↔ Python equivalence | `pip install -r requirements.txt`, then `cd ml && python -m unittest discover -s tests` | Python 3.11, a C compiler |
| EFR32MG26 build, flash and RAM from the linker | see [`sdk_build/`](firmware/port/efr32mg26/sdk_build/README.md) | arm-none-eabi-gcc; fetches Simplicity SDK v2025.6.3 |
| Board checks (kicad-verify `fab` gate) | `kicadverify verify . --gate fab`, as in [`kicad-verify.yml`](.github/workflows/kicad-verify.yml) | KiCad 10.0.9, [kicad-verify](https://github.com/techmiguel/kicad-verify) v0.8.0 |
| C ↔ Python plots | `cd ml && python compare_c.py` and `python compare_app.py` | as above |
| Scenario and fall-timeline plots | `cd ml && python plot_scenarios.py` and `python eval_events.py --model artifacts/synth_v1` | as above |
| Classifier (simulator data only) | `cd ml && python make_synth_dataset.py`, `python train.py --data data/synth_v1.npz --out artifacts/synth_v1`, then `python tools/export_nn.py` from the root | TensorFlow |
| Contract headers and golden vectors | `python tools/gen_contract.py` | Python |
| Fabrication files | `python tools/export_fab.py` | KiCad 10 |
| Board from the schematic (placement and routing) | `sh tools/pcb_build/pipeline.sh` | KiCad 10, Java, Freerouting 2.5.0 |
| Enclosure, lid, coupon and their checks | `freecadcmd` on [`mechanical/enclosure.py`](mechanical/enclosure.py) | FreeCAD 1.1 |
| Mechanics sheet and product renders | `python mechanical/drawing.py`, `python tools/render_views.py` | matplotlib; KiCad for the renders |

## License

[CERN-OHL-S-2.0](LICENSE) (CERN Open Hardware Licence v2, strongly reciprocal) for the
whole project: schematic, board, mechanics, firmware and documentation. How to cite it is in
[`CITATION.cff`](CITATION.cff); what changed and when is in [`CHANGELOG.md`](CHANGELOG.md).
