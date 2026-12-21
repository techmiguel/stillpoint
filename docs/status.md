# Status: what is verified, what is estimated, what is not tested

Last reviewed: 2026-12-21, on `main` at `fb6d7d2` plus the RAM cut of the EFR32MG26 port.

**Short version.** Stillpoint is a complete design checked in simulation. The C firmware
matches the Python reference on simulated rooms, the rev A board passes the kicad-verify
fabrication gate in CI, and the enclosure fits the real board model. The EFR32MG26 port
builds against the real Silicon Labs SDK and, without Matter, fits the module with 200.9 KiB
of RAM left for Matter. No board has been built, no radar has been connected, and nothing
has been measured with people in a room, so there is no detection, posture or fall figure
for the product yet.

## Checked by CI

[`ci.yml`](../.github/workflows/ci.yml) runs on every push: `make -C firmware test` with gcc
and clang (`-Werror`), the Python tests in `ml/tests`, then the C-versus-Python tests again
under AddressSanitizer and UndefinedBehaviorSanitizer.
[`efr32-build.yml`](../.github/workflows/efr32-build.yml) builds the EFR32MG26 port on every
push and fails if the image does not fit the module's flash or RAM. [`kicad-verify.yml`](../.github/workflows/kicad-verify.yml) runs the board checks on
every push that touches `hardware/` or `verification/pcb/`.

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
| Board rev A, [kicad-verify](https://github.com/techmiguel/kicad-verify) `fab` gate | **PASS** with kicad-verify v0.8.0 and KiCad 10.0.9: 30 of 49 requirements verified, 0 failed, 1 not verifiable, 18 not run (independent review and human sign-offs). ERC, DRC, parity, pin maps against the datasheets, circuit checks, Gerber/drill/BOM/CPL against the board, and a JLCPCB 4-layer fab profile that is not yet confirmed against JLCPCB. Every exception has a reason in [`waivers.yaml`](../verification/pcb/waivers.yaml), including the USB D+/D- length difference (full-speed link) and two misreadings by the tool (GND fill islands under U1, U6 silkscreen); the board and its fabrication files were not changed. The KH-LR-001 waiver expires on 2027-01-01, the rest on 2027-06-30 | [`hardware.md`](hardware.md#verification), [`verification/pcb/`](../verification/pcb) |
| EFR32MG26 port against the Simplicity SDK (v2025.6.3, no Matter) | Compiles and links for the MGM260PB32VNA. Flash 91.0 KiB of 3,192 KiB at `-Os`. Static RAM **311.1 KiB of 512 KiB, 200.9 KiB left for Matter**; the radar chain and its frame buffers take 282.5 KiB (591.5 KiB before the RAM cut, with identical C output). Measured from the linker map only; nothing has run on a board. Not compiled: the Matter files and the ZAP cluster, so the RAM Matter needs is not known; `radar_settings.h` is a placeholder with the right dimensions | [`plan.md`](plan.md#f2-build-check-flash-and-ram-from-the-linker), [`sdk_build/`](../firmware/port/efr32mg26/sdk_build/README.md) |

## Verified once at design time (not re-run in CI)

| What | Result | Where |
|---|---|---|
| Schematic and PCB rev A in KiCad | ERC 0 errors (2 intended warnings), DRC 0 violations (KiCad 10.0.9 adds 7 library-mismatch warnings: the six fiducials and U5), 0 unconnected, 0 schematic/PCB differences | [`hardware.md`](hardware.md#verification) |
| Enclosure against the real board STEP | 0 mm³ interference with shell and lid, no plastic in the ±60° antenna cone, tallest part 7.5 mm under 8.4 mm of free height | [`enclosure.py`](../mechanical/enclosure.py) (needs FreeCAD), [`checks.json`](../mechanical/cad/checks.json) |

## Estimated (calculated, not measured)

| What | Estimate | Basis | Where |
|---|---|---|---|
| Compute | ~1.5 M cycles per 100 ms frame, ≈ 20 % of the MCU | block-by-block count | [`architecture.md`](architecture.md#compute-and-memory-budget) |
| Memory | ~140 KB RAM plus the Matter stack. **Superseded:** the SDK build measures 282.5 KiB of static RAM for the radar chain and frame buffers (above); RAM with Matter is neither estimated nor measured | buffer sizes | [`architecture.md`](architecture.md#compute-and-memory-budget) |
| Power | ≈ 60 mA average and ≈ 410 mA peak on 3.3 V | datasheet currents and duty cycle | [`hardware.md`](hardware.md#power-budget) |
| Radome | 1.48 mm λ/2 slab, about 0.15 dB one-way loss | slab model with εr = 2.8 and tan δ = 0.01 assumed; printed PETG is somewhere in 2.6–3.0 | [`drawing.py`](../mechanical/drawing.py) |
| Emission | ≈ 10 dBm EIRP maximum | datasheet TX power + antenna gain | [`hardware.md`](hardware.md#checked-against-the-datasheets) |

## Not tested

- **No hardware exists.** No rev A board, no radar evaluation kit, no EFR32MG26 kit.
- **Nothing with real radar data or people.** Every acceptance criterion (P1–P7, A1–A2,
  F1–F4, S1–S5 in [`requirements.md`](requirements.md#acceptance-criteria-v1)) is
  unmeasured, and the F2 kill criterion against the commercial reference has not been run.
- **Firmware on the MCU:** nothing has run on a board. No cycle measurement, no Matter build
  (the image without Matter fits the module's RAM on paper, from the linker), no commissioning, and the manufacturer cluster
  has not been through ZAP.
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

The port row changes when the port builds with Matter. The board row
changes when the JLCPCB fab profile is confirmed or a waiver expires.
