# Status: what is verified, what is estimated, what is not tested

Last reviewed: 2026-12-21, on `main` at `a76582a`.

**State: design complete, not fabricated (yet). The project is closed at this point.** Everything
that can be designed and checked without hardware is done and checked in CI. Nothing has
been built, run on a microcontroller or measured with people. The
[last section](#what-it-would-take-to-build-and-test-it-in-order) lists, in order, what
whoever picks it up would have to do to build and test it.

**Short version.** Stillpoint is a complete design checked in simulation. The C firmware
matches the Python reference on simulated rooms, the rev A board passes the kicad-verify
fabrication gate in CI, and the enclosure fits the real board model. The EFR32MG26 port
builds against the real Silicon Labs SDK and, without Matter, fits the module with 200.9 KiB
of RAM left for Matter. No board has been fabricated yet, no radar has been connected, and nothing
has been measured with people in a room, so there is no detection, posture or fall figure
for the product yet.

## Checked by CI

[`ci.yml`](../.github/workflows/ci.yml) runs on every push: `make -C firmware test` with gcc
and clang (`-Werror`), the Python tests in `ml/tests`, then the C-versus-Python tests again
under AddressSanitizer and UndefinedBehaviorSanitizer.
[`efr32-build.yml`](../.github/workflows/efr32-build.yml) builds the EFR32MG26 port on every
push and fails if the image does not fit the module's flash or RAM. [`kicad-verify.yml`](../.github/workflows/kicad-verify.yml) runs the board checks on
every push that touches `hardware/` or `verification/pcb/`. [`check_repo.py`](../tools/check_repo.py), also in `ci.yml`, fails
on a broken link or heading in the docs and when the Gerber zip that would be ordered
differs from the Gerber folder.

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
| Board rev A, [kicad-verify](https://github.com/techmiguel/kicad-verify) `fab` gate | **PASS** with kicad-verify v0.8.0 and KiCad 10.0.9: 30 of 49 requirements verified, 0 failed, 1 not verifiable, 18 not run (independent review and human sign-offs). ERC, DRC, parity, pin maps against the datasheets, circuit checks, Gerber/drill/BOM/CPL against the board, and a JLCPCB 4-layer fab profile that is not yet confirmed against JLCPCB. Every exception has a reason in [`waivers.yaml`](../verification/pcb/waivers.yaml), including the USB D+/D- length difference (full-speed link) and two misreadings by the tool (GND fill islands under U1, U6 silkscreen); the board and its fabrication files were not changed. All waivers expire on 2027-06-30 | [`hardware.md`](hardware.md#verification), [`verification/pcb/`](../verification/pcb) |
| EFR32MG26 port against the Simplicity SDK (v2025.6.3, no Matter) | Compiles and links for the MGM260PB32VNA. Flash 91.0 KiB of 3,192 KiB at `-Os`. Static RAM **311.1 KiB of 512 KiB, 200.9 KiB left for Matter**; the radar chain and its frame buffers take 282.5 KiB (591.5 KiB before the RAM cut, with identical C output). Measured from the linker map only; nothing has run on a board. Not compiled: the Matter files and the ZAP cluster, so the RAM Matter needs is not known; `radar_settings.h` is a placeholder with the right dimensions | [build check](#build-check-flash-and-ram-from-the-linker), [`sdk_build/`](../firmware/port/efr32mg26/sdk_build/README.md) |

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

- **No hardware exists yet.** No rev A board, no radar evaluation kit, no EFR32MG26 kit.
- **Nothing with real radar data or people.** Every acceptance criterion (P1–P7, A1–A2,
  F1–F4, S1–S5 in [`requirements.md`](requirements.md#acceptance-criteria-v1)) is
  unmeasured, and the kill criterion against the commercial reference
  ([requirements](requirements.md#kill-criterion)) has not been run.
- **Firmware on the MCU:** nothing has run on a board. No cycle measurement, no Matter build
  (the image without Matter fits the module's RAM on paper, from the linker), no commissioning, and the manufacturer cluster
  has not been through ZAP.
- **Enclosure on the bench:** radome coupons, 2.4 GHz detuning by the plastic and die
  temperature in the closed enclosure (risks R9–R11 [below](#open-risks-and-known-limitations)).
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

## Build check: flash and RAM from the linker

Port without Matter (radar chain, Infineon driver over SPIDRV, COBS diagnostics,
NVM3, FreeRTOS) linked for the MGM260PB32VNA with Simplicity SDK v2025.6.3 and
arm-none-eabi-gcc 13.2. Measured by the linker map; nothing has run on a board.

| | Budget | `-Os` | `-O2` |
|---|---|---:|---:|
| Flash: code, constants, initial data | 3,192 KiB (3,200 minus the token page) | 91.0 KiB (2.8 %) | 100.6 KiB (3.2 %) |
| Flash reserved for NVM3 (SDK default) | | 40 KiB | 40 KiB |
| RAM, static: `.data` + `.bss` + 4 KiB main stack + 16 KiB FreeRTOS heap | 512 KiB | **311.1 KiB (60.8 %)** | **311.3 KiB (60.8 %)** |
| RAM of the radar chain and frame buffers | ~140 KiB estimated ([architecture](architecture.md#compute-and-memory-budget)) | 282.5 KiB | 282.5 KiB |
| RAM left for Matter (its stack, Thread, tasks and heap) | | **200.9 KiB** | 200.7 KiB |
| Link with the device memory map | | **ok** | ok |

The first build of the port needed 591.5 KiB (`-Os`), 79.5 KiB more than the module
has. Seven changes brought it to 311.1 KiB without changing a single computed value:
the C chain's output (detections, tracks, contract records, posture and fall decisions)
is byte-for-byte the same as before on every simulated scene, so the C ↔ Python
equivalence is unchanged.

| Change | RAM saved |
|---|---:|
| Micro-motion path: subtract each cell's mean when reading the ring buffer instead of keeping a mean-removed copy (`D` in `dsp.c`); a 2.2 KiB table of means remains | 110.3 KiB |
| Range-Doppler map computed in place over the range spectrum (`X`), instead of a second buffer (`RD`); the zero-Doppler values for the micro-motion ring are taken first | 48.0 KiB |
| Tracker clusters share one pool of 48 member slots instead of 48 slots each | 51.7 KiB |
| CFAR keeps only the 48 strongest candidates as it scans (same order and ties as sorting them all), instead of a list for all 2,048 cells | 23.4 KiB |
| Port: the FIFO is unpacked from its 12-bit bytes straight into the int16 frame, without the uint16 copy | 24.0 KiB |
| Per-track model windows keep the quantized int16 values (what the record carries) and convert them when the model runs | 15.0 KiB |
| Motion trail of the tracker stores the cluster positions as `float`, which is what they are | 8.0 KiB |

The largest RAM objects now (`-Os`): the application state `rf_app_t`, 213.5 KiB (DSP
169.9 KiB, of which 112.5 KiB is the 10 s micro-motion ring buffer and 48.0 KiB the
spectrum; tracker 26.9 KiB; per-track windows 16.6 KiB); the ADC frame (24.0 KiB) and
the packed FIFO bytes (18.0 KiB) in `radar_port.c`; the assignment list of the tracker,
12.0 KiB. The chain is still twice the ~140 KiB estimate because it works in `float`
complex where the estimate assumed q15. The next cuts, if Matter needs more room: the
tracker's assignment list can go without changing any value (12 KiB); the micro-motion
ring in 16 bits would save 56 KiB but changes the numbers in C and Python and needs
checking that breathing is still found under strong static clutter.

Matter is not part of this build, so whether 200.9 KiB is enough for it is not known
until the port builds with Matter. All figures come from the linker; nothing has run
on a board.

Not compiled in this check: `matter_bridge.cpp`, `app_radar_init.cpp` and the ZAP
cluster (Matter, next step); the real `radar_settings.h` from Radar Fusion GUI (a
placeholder with the same dimensions and an all-zero register list stands in).
Found and fixed by the build: SLC names the EUSART SPI instance
`sl_spidrv_eusart_radar_handle`, not `sl_spidrv_radar_handle`.

## Open risks and known limitations

None of these can be closed without hardware. R3 and R8 are accepted for v1; the rest are open.


| ID | Risk / limitation | Probability | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| R1 | The simulator is optimistic: real breathing is weaker and multipath more complex | high | high | real kit data before any fine tuning (step 1 below); no synthetic metric is published | open |
| R2 | Fixed interferers (fan) count as a person until learned (20 s in simulation) | medium | medium | persist learned zones; manual excluded zones; measure in bench scenarios G1–G2 | open |
| R3 | Two still people at the same range (±6 cm) give a single breathing detection with a blended angle | medium | medium | room logic keeps both static tracks; documented; more chirps/RX in v2 | accepted for v1 |
| R4 | Identity swaps when two people cross | medium | low for count, medium for posture | association penalty between a still track and a fast measurement; swap metric on the bench | partly mitigated |
| R5 | The EFR32MG26 MVP or RAM is not enough for DSP + Matter | medium | high | measure on the kit (step 2); plan B (PSoC Edge E84 + EFR32MG24 RCP) | open: without Matter the port now needs 311.1 KiB of static RAM and leaves 200.9 KiB; the Matter build decides ([build check](#build-check-flash-and-ram-from-the-linker)) |
| R6 | Lying on a high or low bed mistaken for a fall | medium | high | height rule (0.55 m) + a configurable "bed" zone where lying is not a fall; scenario A3 | open |
| R7 | Home Assistant does not expose the manufacturer cluster (count, postures) | high | medium | essentials in standard clusters; count per zone; follow Matter's evolution | open |
| R8 | Simulated falls ≠ real falls of older people | certain | high | stated next to every metric; include slow falls and falls from sitting; never presented as a medical device | accepted |
| R9 | A printed radome detunes the radar (thickness, humidity, pigments) | medium | medium | thickness coupons measured with the kit; natural PETG, 100 % infill | open |
| R10 | Plastic next to the module antenna detunes 2.4 GHz | medium | medium | measure RSSI with and without the enclosure; thin the wall in that sector if more than 3 dB is lost | open |
| R11 | Radar die temperature inside the closed enclosure | low | medium | ~60 mW average; read the internal sensor in the closed enclosure, keep it below 70 °C | open |
| R12 | MGM260P and KC2016 not stocked at JLCPCB | high | low | Global Sourcing or consigned parts; KC2016 alternative to be checked for ≤ 1 ps jitter | open |

## What it would take to build and test it, in order

For whoever picks the project up. Each step ends with a measurable result, and the
numbers to meet were fixed before any design work ([requirements](requirements.md#acceptance-criteria-v1)).
The board is ordered only after step 3, because any pin, clock or power change the kits
ask for has to land in the board first.

1. **Real radar data on a PC.** Infineon BGT60TR13C evaluation kit over USB, captured with
   [`ml/capture_kit.py`](../ml/capture_kit.py) (ready, tested on simulated input). Run the
   Python reference on real frames in two rooms and tune CFAR, the breathing thresholds and
   interferer learning. Done when P1, P2 and P4 are met offline in both rooms. This is the
   first contact with risk R1.
2. **Firmware on the EFR32MG26 kit.** Kit plus the radar board over SPI, following
   [`firmware/port/efr32mg26/README.md`](../firmware/port/efr32mg26/README.md): the real
   `radar_settings.h` from Radar Fusion GUI, the Matter build and the ZAP cluster (does it fit
   the 200.9 KiB left?), cycles per frame on the TP10 GPIO, commissioning with Home
   Assistant. Done when the compute budget is ≤ 50 % and the diagnostic stream matches the
   Python reference on the same scenario.
3. **Kill criterion.** At least 7 days on the [bench](test-bench.md) next to an Aqara FP2.
   If the prototype does not match it on P1, P2 and P3, the project stops or is
   re-planned in writing before any board is ordered
   ([requirements](requirements.md#kill-criterion)).
4. **Data and model.** A consented campaign ([data protocol](data-protocol.md)): ≥ 12 people,
   ≥ 4 rooms, ≥ 150 simulated falls on a mat; retrain on real data with the split by person
   and room. Done when A1, A2, F1 and F4 are met on the test split. The current model,
   trained on simulator data only, is replaced.
5. **Order rev A.** Before ordering: apply any change from steps 1–3, re-run the
   kicad-verify `fab` gate (its waivers expire on 2027-06-30), confirm the JLCPCB 4-layer
   profile, check the CPL rotations in JLCPCB's viewer, and source the MGM260P and the
   KC2016 (R12). Print the radome coupon ([`radome_coupon.stl`](../mechanical/cad/radome_coupon.stl))
   and pick the thickness with the best SNR on the kit (R9). Bring the board up with the
   [checklist](hardware.md#bring-up-checklist) and fill the human sign-offs in
   [`signoff.yaml`](../verification/pcb/signoff.yaml). Done when the board's contract records
   match the kit's on the same scenario and S3–S5 are met.
6. **Final bench.** 30 sensor-days of daily life plus the scripted scenarios, next to the
   reference. Every criterion in [requirements](requirements.md#acceptance-criteria-v1) is
   reported with its n and its 95 % interval by [`bench/report.py`](../bench/report.py).
