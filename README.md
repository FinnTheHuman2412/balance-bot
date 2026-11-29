# balance-bot

A two-wheeled self-balancing robot with its control loop in an FPGA (VHDL, verified with cocotb), Python simulations for controller design, and a Raspberry Pi 5 for vision.

## Goal

Keep the robot upright with an FPGA control loop running at a fixed rate. Then add speed and heading control, and finally navigation driven by the camera on the Pi.

## Layout

| Folder  | Contents                                             |
|---------|------------------------------------------------------|
| `sim/`  | Python models of the plant and controllers           |
| `rtl/`  | VHDL source (IMU interface, filter, PID, PWM, comms) |
| `tb/`   | cocotb testbenches (GHDL)                            |
| `pi/`   | Raspberry Pi 5 vision and high-level control code    |
| `pcb/`  | KiCad schematics and board layout                    |
| `cad/`  | Mechanical parts (chassis, mounts)                   |
| `docs/` | Notes, diagrams, datasheets                          |

## Running the simulations

```bash
cd sim
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python <script>.py
```

Plots and animations are written as `.png`/`.gif` files. Git ignores them.

## Roadmap

1. **Simulate.** Model the inverted pendulum in Python and tune the complementary filter and PID loop.
2. **RTL and verification.** Write the IMU reader, filter, PID and PWM blocks in VHDL, check them with cocotb against the Python model, and run them on the FPGA board.
3. **Balance.** Build the hardware (PCB, chassis, motors) and get it balancing in place.
4. **Drive.** Add an outer loop for speed and heading, with commands from the Pi over UART/SPI.
5. **See.** Use the Pi 5 camera to follow a line or target and avoid obstacles.
