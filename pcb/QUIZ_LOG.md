# PCB quiz log

One entry per board, added at the pre-export review (see CLAUDE.md, teaching rule 2).

| Date | Board / rev | Question | Your answer (summary) | Key point |
|------|-------------|----------|-----------------------|-----------|
| 2026-12-05 | cam-adapter rev A (Phase 1) | Why does the XCLK series resistor sit at the FPGA end and the PCLK one at the sensor end? | Series termination goes at the driver. R + driver impedance ≈ trace Z0, so the reflection from the high-Z receiver is absorbed at the source. | ✅ Correct. Nuance: Z0 on a 1.6 mm 2-layer board is ~130 Ω, not 50 Ω, and whether a line is "long" depends on edge rise time, not clock frequency. |
| 2026-12-07 | ecp5-cam rev A (Phase 1, schematic) | The SDRAM CS#/CKE/DQM pull-ups went from 10k to 4.7k. Why wasn't 10k enough, and what would 470 Ω cost? | 10k: the ECP5's config-time pull-down (≤ 150 µA) drops ~1.5 V, leaving ~1.8 V, below the SDRAM's VIH of 2.0 V. 4.7k gives ~2.6 V. 470 Ω: ~7 mA per pin when driven low, which wastes power and raises VOL. "A pull-up must beat leakage but lose to drivers." | ✅ Correct. Added: the ECP5 pull-down is a *current source*, so the drop is simply I × R. 7 mA is nearly the whole 8 mA drive budget set by D-SIDE, so VOL climbs toward the SDRAM's 0.8 V VIL. And 4 pins × 7 mA = 28 mA of DC current returning through the bank's GND balls adds ground bounce for the whole bus. |
