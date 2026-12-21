# Changelog

What changed and when. Dates are when the change reached `main`. The board files have not
changed since rev A.

## v1.0.0-design: design complete, not fabricated (yet) (2026-12-21)

Tag [`v1.0.0-design`](https://github.com/techmiguel/stillpoint/releases/tag/v1.0.0-design),
with the fabrication and print files attached to its release. The project is closed at this
point: designed, checked in CI, not fabricated (yet).

- **Status.** [`docs/status.md`](docs/status.md) is the single page for what is verified, what
  is estimated, what is not tested, the open risks, and the steps to build and test it, in
  order. The internal phase plan was removed; its build-check table, risks and remaining
  steps moved there.
- **Board checks in CI.** The kicad-verify v0.8.0 `fab` gate runs on every change to the
  board (KiCad 10.0.9 pinned by digest): PASS, 30 of 49 requirements verified, 18 not run
  (independent review and human sign-offs). Every exception has a reason in
  [`waivers.yaml`](verification/pcb/waivers.yaml); all of them expire on 2027-06-30. Three
  waivers that matched no finding were removed. The board and its fabrication files were not
  changed.
- **EFR32MG26 port built against the Silicon Labs SDK in CI** (Simplicity SDK v2025.6.3,
  without Matter, `-Os` and `-O2`). The job fails if the image does not fit the module.
- **RAM cut from 591.5 KiB to 311.1 KiB** of the module's 512 KiB, leaving 200.9 KiB for
  Matter, with byte-for-byte the same output from the C chain on every simulated scene.
- **Fixed:** the port named the SPI instance `sl_spidrv_radar_handle`; the SDK generates
  `sl_spidrv_eusart_radar_handle`.
- **Docs:** status wording across the README and docs; the model size is 16 KB
  (15,984 B); the README states the C ↔ Python agreement as CI checks it (≥ 99 % of
  quantized records identical); repository map, reproduction table, documentation index,
  [`CITATION.cff`](CITATION.cff), and a CI check for broken internal links and for the
  Gerber zip matching the Gerber folder.

## rev A (2026-10-09)

Tag [`rev-a`](https://github.com/techmiguel/stillpoint/releases/tag/rev-a), with the
fabrication files attached to its release.

- Rev A board: KiCad schematic and Ø60 mm 4-layer PCB, placed and routed by scripts,
  ERC 0 errors, DRC 0 violations, no schematic/PCB differences; Gerber, drill, BOM and CPL
  for JLCPCB, schematic PDF and STEP.
- FreeCAD enclosure, lid and λ/2 radome with interference checks against the board STEP.
- Python reference chain (FMCW simulator, two-path DSP, tracker with room logic, feature
  contract v1, int8 classifier, fail-safe decision) and its regression scenarios.
- Portable C firmware checked against the Python reference, the EFR32MG26 port sources,
  bench tooling, acceptance criteria fixed on 2026-10-05.
