# Documentation

Start with [status](status.md): what is verified, what is only estimated, and what is not
tested yet.

| Page | What it covers |
|---|---|
| [status.md](status.md) | verified, estimated and untested items; build check from the linker; open risks; steps to build and test it, in order |
| [requirements.md](requirements.md) | scope of v1, design answers to known sensor failures, acceptance criteria fixed before any hardware, kill criterion |
| [architecture.md](architecture.md) | blocks, key decisions, component choice, radar parameters, compute and memory budget, interfaces and the feature contract |
| [hardware.md](hardware.md) | rev A board: stackup, radar layout and power, pin map, BOM, power budget, verification, fabrication, bring-up |
| [matter.md](matter.md) | Matter endpoints, clusters and reporting policy |
| [regulatory.md](regulatory.md) | 60 GHz emission limits in Europe and how the design enforces them |
| [data-protocol.md](data-protocol.md) | consent, recording sessions, split by person and room |
| [test-bench.md](test-bench.md) | bench scenarios and how every criterion is computed |
| [references.md](references.md) | datasheets and application notes used for rev A |

Firmware port: [firmware/port/efr32mg26](../firmware/port/efr32mg26/README.md) and its
[SDK build check](../firmware/port/efr32mg26/sdk_build/README.md).
Board verification setup: [verification/pcb](../verification/pcb).
