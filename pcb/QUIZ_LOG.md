# PCB quiz log

One entry per board, added at the pre-export review (see CLAUDE.md, teaching rule 2).

| Date | Board / rev | Question | Your answer (summary) | Key point |
|------|-------------|----------|-----------------------|-----------|
| 2026-12-05 | cam-adapter rev A (Phase 1) | Why does the XCLK series resistor sit at the FPGA end and the PCLK one at the sensor end? | Series termination goes at the driver. R + driver impedance ≈ trace Z0, so the reflection from the high-Z receiver is absorbed at the source. | ✅ Correct. Nuance: Z0 on a 1.6 mm 2-layer board is ~130 Ω, not 50 Ω, and whether a line is "long" depends on edge rise time, not clock frequency. |
