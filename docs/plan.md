# Plan and risks

Each phase ends at a gate with a verifiable criterion. A phase does not start until the
previous one is closed.

| Phase | Content | Exit gate | Status |
|---|---|---|---|
| **F0** Definition | scope, numeric criteria, contract v1, interfaces, consent, reference chain in simulation | documents reviewed; tests green | **done (2026-10-05)** |
| **F1** Kit + PC | BGT60TR13C evaluation kit over USB; capture with Infineon's radar SDK; run `radarref` on real data; tune CFAR, breathing thresholds and interferer learning | P1, P2, P4 met *offline* in 2 rooms | tools ready; capture pending |
| **F2** Embedded kit | EFR32MG26 kit + radar board over SPI; port DSP, tracking and decision; Matter with HA; measure cycles and RAM; ≥ 7-day comparison against an Aqara FP2 | **kill criterion** (P1, P2, P3 ≥ reference); compute budget ≤ 50 % | firmware written and tested on PC; the port without Matter builds against the SDK and fits the module's RAM; Matter build pending |
| **F3** Data and model | consented campaign: ≥ 12 people, ≥ 4 rooms, ≥ 150 simulated falls on a mat; retrain on real data; split by person and room | A1, A2, F1, F4 on the test split | pending |
| **F4** Own board rev A | schematic and PCB, radome from coupons, enclosure; bring-up | contract records match the kit's on the same scenario; S3–S5 | **designed and verified; order after F2** |
| **F5** Final bench | 30 sensor-days of daily life, scripted scenarios, comparison with the reference | every criterion in [requirements](requirements.md#acceptance-criteria-v1) | pending |
| **F6** Publication | metrics report with CIs, anonymized bench data, open design | — | pending |

## Done ahead of the hardware

Everything that can be written and checked on a PC has been done, so the phases that need
hardware start by measuring instead of programming. None of this closes a gate: gates
need real measurements.

| Phase | Done | How it was checked | Still needed for the gate |
|---|---|---|---|
| F0 | Python reference chain: FMCW simulator, two-path DSP, tracking with room logic, contract, int8 classifier, decision; regression scenarios for the known failures | `ml/tests` | — |
| F1 | `ml/capture_kit.py` (capture with the Infineon SDK, same conversion as the firmware), `bench/` (annotation, events, Home Assistant export, report with CIs) | `ml/tests/test_bench.py`, demo report in [img/bench_demo](img/bench_demo/report.md) | captures in 2 real rooms |
| F2 | Complete C firmware (DSP, tracking, int8 inference, decision, application) identical to Python; EFR32MG26 port (driver, Matter with a manufacturer cluster, COBS diagnostics, room configuration in NVM3) | C ↔ Python equivalence end to end with gcc and clang, ASan/UBSan; the port without Matter builds against Simplicity SDK v2025.6.3 in CI, flash and RAM from the linker | build with Matter and check it fits the 200.9 KiB of RAM left, measure cycles on the kit, 7 days against an Aqara FP2 |
| F4 | Rev A schematic and 4-layer PCB, placed and routed, with fabrication files; enclosure, lid, λ/2 radome and coupon in FreeCAD | ERC/DRC clean, no schematic/PCB differences; kicad-verify 0.8.0 `fab` gate PASS in CI (KiCad 10.0.9, exceptions in `verification/pcb/waivers.yaml`); `mechanical/enclosure.py` assertions with the real board STEP | order after F2 ([hardware](hardware.md)) |

CI (`.github/workflows/ci.yml`) runs the firmware tests with gcc and clang and the
C ↔ Python equivalence under sanitizers on every push.
`.github/workflows/efr32-build.yml` builds the EFR32MG26 port against the Silicon
Labs SDK on every push ([`firmware/port/efr32mg26/sdk_build`](../firmware/port/efr32mg26/sdk_build/README.md))
and fails if the image does not fit the module's flash or RAM.
`.github/workflows/kicad-verify.yml` runs the kicad-verify `fab` gate on the rev A board on
every push that touches `hardware/` or `verification/pcb/`.

### F2 build check: flash and RAM from the linker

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

## Material for F1–F2

| Item | Use |
|---|---|
| Infineon BGT60TR13C evaluation kit with USB base board | real frames on the PC |
| Silicon Labs EFR32MG26 development kit | embedded DSP, Matter/Thread |
| Thread border router (HA with Matter Server + Thread adapter) | commissioning and bench |
| Aqara FP2 | commercial reference on the bench |
| Crash mat ≥ 5 cm | fall protocol |
| Standing fan, mirror ≥ 1 m², curtain | ghost scenarios |

## Risks and known limitations

| ID | Risk / limitation | Probability | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| R1 | The simulator is optimistic: real breathing is weaker and multipath more complex | high | high | F1 with real data before any fine tuning; no synthetic metric is published | open |
| R2 | Fixed interferers (fan) count as a person until learned (20 s in simulation) | medium | medium | persist learned zones; manual excluded zones; measure in G1–G2 | open |
| R3 | Two still people at the same range (±6 cm) give a single breathing detection with a blended angle | medium | medium | room logic keeps both static tracks; documented; more chirps/RX in v2 | accepted for v1 |
| R4 | Identity swaps when two people cross | medium | low for count, medium for posture | association penalty between a still track and a fast measurement; swap metric on the bench | partly mitigated |
| R5 | The EFR32MG26 MVP or RAM is not enough for DSP + Matter | medium | high | measure in F2; plan B (PSoC Edge E84 + EFR32MG24 RCP) | open: without Matter the port now needs 311.1 KiB of static RAM and leaves 200.9 KiB; the Matter build decides ([F2 build check](#f2-build-check-flash-and-ram-from-the-linker)) |
| R6 | Lying on a high or low bed mistaken for a fall | medium | high | height rule (0.55 m) + a configurable "bed" zone where lying is not a fall; scenario A3 | open |
| R7 | Home Assistant does not expose the manufacturer cluster (count, postures) | high | medium | essentials in standard clusters; count per zone; follow Matter's evolution | open |
| R8 | Simulated falls ≠ real falls of older people | certain | high | stated next to every metric; include slow falls and falls from sitting; never presented as a medical device | accepted |
| R9 | A printed radome detunes the radar (thickness, humidity, pigments) | medium | medium | thickness coupons measured with the kit; natural PETG, 100 % infill | open |
| R10 | Plastic next to the module antenna detunes 2.4 GHz | medium | medium | measure RSSI with and without the enclosure; thin the wall in that sector if more than 3 dB is lost | open |
| R11 | Radar die temperature inside the closed enclosure | low | medium | ~60 mW average; read the internal sensor in the closed enclosure, keep it below 70 °C | open |
| R12 | MGM260P and KC2016 not stocked at JLCPCB | high | low | Global Sourcing or consigned parts; KC2016 alternative to be checked for ≤ 1 ps jitter | open |
