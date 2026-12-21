# Status: what is verified, what is estimated, what is not tested

Last reviewed: 2026-12-21, on `main` at `e394da7`.

**Short version.** Stillpoint is a complete design checked in simulation. The C firmware
matches the Python reference on simulated rooms, the rev A board passed its electrical and
fabrication checks at design time (a newer kicad-verify finds three open issues), and the
enclosure fits the real board model. No board has been built, no radar has been connected, and nothing has been measured with people in a room, so
there is no detection, posture or fall figure for the product yet.

## Verified, and re-checked by CI on every push

[`ci.yml`](../.github/workflows/ci.yml) runs `make -C firmware test` with gcc and clang
(`-Werror`) and the Python tests in `ml/tests`, then the C-versus-Python tests again under
AddressSanitizer and UndefinedBehaviorSanitizer.

| What | How it is checked | Where |
|---|---|---|
| C firmware ↔ Python reference, end to end | Simulated "fall" scene through the whole C application: same people count, same posture and fall decisions, same alarm time | [`test_firmware.py`](../ml/tests/test_firmware.py) (`test_full_app_matches_python_end_to_end`) |
| C DSP and tracker ↔ Python | "fall" and "mirror" scenes: same count on every frame, ≥ 99 % of quantized feature records identical | [`test_firmware.py`](../ml/tests/test_firmware.py) (`test_dsp_and_tracker_match_python`), [`compare_c.py`](../ml/compare_c.py) |
| int8 inference in C ↔ TFLite | 0 mismatches over 32 windows × 4 logits; the build fails if the model hash does not match | [`test_nn.c`](../firmware/tests/test_nn.c), [`nn_vectors.h`](../firmware/tests/nn_vectors.h), [`model_guard.h`](../firmware/src/model_guard.h) |
| Feature contract v1 (66 bytes) | Round trip, CRC, saturation, rounding, hash, generated C headers up to date; 6 golden records and 240 decision vectors in C | [`test_core.py`](../ml/tests/test_core.py), [`test_host.c`](../firmware/tests/test_host.c), [`features_v1.yaml`](../contracts/features_v1.yaml) |
| Fail-safe decision logic | A fall is confirmed; getting up cancels it; occlusion during a suspected fall gives "uncertain", never silence; low confidence and out-of-distribution input are declared | [`test_core.py`](../ml/tests/test_core.py) (`DecisionTest`) |
| Radio limits | Default configuration inside 57–64 GHz; out-of-band settings rejected, in Python and in C | [`test_core.py`](../ml/tests/test_core.py) (`RadioLimitsTest`), [`radar_limits.h`](../firmware/src/radar_limits.h) |
| Regression scenarios, **in the simulator only** | Still person kept as occluded when someone walks in front; fan learned as an interferer; mirror ghost not counted; entry → occupied ≤ 1 s | [`test_scenarios.py`](../ml/tests/test_scenarios.py) |
| Train/test split by person and room | Enforced in code; a leak is detected | [`split.py`](../ml/radarref/split.py), [`test_core.py`](../ml/tests/test_core.py) (`SplitTest`) |
| Capture and bench tooling | Kit capture unpacking matches the firmware's; bench report, Wilson and Poisson intervals, a small n cannot pass a rate criterion; annotator and Home Assistant export — all on made-up data | [`test_firmware.py`](../ml/tests/test_firmware.py), [`test_bench.py`](../ml/tests/test_bench.py) |

## Verified once at design time (not re-run in CI)

| What | Result | Where |
|---|---|---|
| Schematic and PCB rev A | ERC 0 errors (2 intended warnings), DRC 0 of any severity, 0 unconnected, 0 schematic/PCB differences | [`hardware.md`](hardware.md#verification) |
| [kicad-verify](https://github.com/techmiguel/kicad-verify) `verify` | PASS in October 2026 with the kicad-verify version of the time, with every exception and its reason in [`waivers.yaml`](../verification/pcb/waivers.yaml); that report is not committed. **Re-run with kicad-verify v0.8.0 (KiCad 10.0.9), the `fab` gate is blocked by three findings in the board**, pending a fix or a waiver: silkscreen of U6 over its pads (PCB-SILK-001), USB D+/D- lengths 5.67 mm apart against a 1.5 mm limit (PCB-USB-001), and two unconnected GND fill islands on B.Cu under U1 (PCB-ZONE-001). The waivers also carry expiry dates, the first on 2027-01-01 | [`verification/pcb/`](../verification/pcb), [`plan.md`](plan.md#done-ahead-of-the-hardware) |
| Enclosure against the real board STEP | 0 mm³ interference with shell and lid, no plastic in the ±60° antenna cone, tallest part 7.5 mm under 8.4 mm of free height | [`enclosure.py`](../mechanical/enclosure.py) (needs FreeCAD), [`checks.json`](../mechanical/cad/checks.json) |
| EFR32MG26 port | Only syntax-checked (`gcc -fsyntax-only`) against stub headers with the SDK signatures. The stubs are not in the repo, and the port has never been built against the Simplicity SDK | [`port/efr32mg26/README.md`](../firmware/port/efr32mg26/README.md) |

## Estimated (calculated, not measured)

| What | Estimate | Basis | Where |
|---|---|---|---|
| Compute | ~1.5 M cycles per 100 ms frame, ≈ 20 % of the MCU | block-by-block count | [`architecture.md`](architecture.md#compute-and-memory-budget) |
| Memory | ~140 KB RAM plus the Matter stack | buffer sizes | [`architecture.md`](architecture.md#compute-and-memory-budget) |
| Power | ≈ 60 mA average and ≈ 410 mA peak on 3.3 V | datasheet currents and duty cycle | [`hardware.md`](hardware.md#power-budget) |
| Radome | 1.48 mm λ/2 slab, about 0.15 dB one-way loss | slab model with εr = 2.8 and tan δ = 0.01 assumed; printed PETG is somewhere in 2.6–3.0 | [`drawing.py`](../mechanical/drawing.py) |
| Emission | ≈ 10 dBm EIRP maximum | datasheet TX power + antenna gain | [`hardware.md`](hardware.md#checked-against-the-datasheets) |

## Not tested

- **No hardware exists.** No rev A board, no radar evaluation kit, no EFR32MG26 kit.
- **Nothing with real radar data or people.** Every acceptance criterion (P1–P7, A1–A2,
  F1–F4, S1–S5 in [`requirements.md`](requirements.md#acceptance-criteria-v1)) is
  unmeasured, and the F2 kill criterion against the commercial reference has not been run.
- **Firmware on the MCU:** no SDK build, no cycle or RAM measurement, no Matter
  commissioning, and the manufacturer cluster has not been through ZAP.
- **Enclosure on the bench:** radome coupons, 2.4 GHz detuning by the plastic and die
  temperature in the closed enclosure (risks R9–R11 in [`plan.md`](plan.md#risks-and-known-limitations)).
- **Board in hand:** the human sign-offs (1:1 print, polarities, CPL rotations, bring-up)
  are open; [`signoff.yaml`](../verification/pcb/signoff.yaml) is empty.
- **Simulator realism:** the simulator is expected to be optimistic (risk R1). The
  scenarios above show the logic behaves as designed on simulated physics, not that it
  works in a real room.

## Numbers that must not be quoted as results

- The classifier in [`ml/artifacts/synth_v1`](../ml/artifacts/synth_v1) was trained and
  tested on simulator data only. Its [`report.json`](../ml/artifacts/synth_v1/report.json)
  says so: it validates the training chain, not the product.
- The bench demo in [`img/bench_demo`](img/bench_demo/report.md) uses made-up devices to
  test the report tool.

## Next changes to this page

Two CI additions are in progress: building the EFR32MG26 port against the Simplicity SDK
with flash and RAM from the linker, and the kicad-verify fabrication gate on the board.
When they land, the port and kicad-verify rows move to the first table, and the
kicad-verify row records whether the three findings were fixed or waived.
