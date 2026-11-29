"""
Self-balancing robot sim: nonlinear inverted pendulum on wheels.
Noisy IMU -> 2-state Kalman filter (angle + gyro bias) -> PID -> PWM -> wheel motors.

Play:
    python balance_bot_sim.py                          # default tuning
    python balance_bot_sim.py --r 0.03                 # trust the accel too much -> falls instantly
    python balance_bot_sim.py --ideal                  # perfect sensors: is the controller itself OK?
    python balance_bot_sim.py --kp 10 --ki 0           # too soft?
    python balance_bot_sim.py --ki 0 --bias 0.1        # watch it drift
    python balance_bot_sim.py --no-kf                  # raw accel angle -> falls?
    python balance_bot_sim.py --push 3.0               # bigger shoves
    python balance_bot_sim.py --gif                    # save an animation (needs pillow)
"""
import argparse
import numpy as np
import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--kp", type=float, default=25.0)
p.add_argument("--ki", type=float, default=40.0)
p.add_argument("--kd", type=float, default=1.2)
p.add_argument("--q_angle", type=float, default=1e-4)
p.add_argument("--q_bias", type=float, default=3e-6)
p.add_argument("--r", type=float, default=5.0)
p.add_argument("--bias", type=float, default=0.05, help="initial gyro bias [rad/s]")
p.add_argument("--push", type=float, default=1.5, help="push strength [rad/s kick]")
p.add_argument("--pwm_bits", type=int, default=10)
p.add_argument("--no-kf", action="store_true")
p.add_argument("--ideal", action="store_true", help="perfect sensing (tests the controller alone)")
p.add_argument("--gif", action="store_true")
p.add_argument("--seed", type=int, default=2)
a = p.parse_args()
rng = np.random.default_rng(a.seed)

# ---------------- physics ----------------
g, L = 9.81, 0.12            # gravity, distance wheel axle -> centre of mass [m]
r_w = 0.033                  # wheel radius [m] (65 mm wheel)
K_m, tau = 1.6, 0.06         # wheel speed per duty [m/s], motor time constant [s]
dt, T = 0.005, 15.0          # 200 Hz control loop
n = int(T / dt); t = np.arange(n) * dt
push_times = [3.0, 6.5, 10.0, 12.5]

# sensor noise
gyro_sigma, bias_walk = 0.02, 2e-4
acc_sigma, acc_couple = 0.06, 1.0   # accel angle is corrupted by wheel acceleration

# ---------------- state ----------------
th, th_d = 0.08, 0.0          # start tilted ~4.6 deg
x_pos, v = 0.0, 0.0           # wheel position / speed
bias = a.bias
xk = np.zeros(2); P = np.diag([0.1, 0.01])
A = np.array([[1, -dt], [0, 1]]); B = np.array([dt, 0]); Q = np.diag([a.q_angle, a.q_bias])
integ = 0.0
levels = 2 ** (a.pwm_bits - 1)
fell_at = None

keys = ["th", "est", "acc", "duty", "x", "bias", "bias_est"]
log = {k: np.full(n, np.nan) for k in keys}

for k in range(n):
    # --- pushes (sudden angular velocity kick) ---
    if any(abs(t[k] - tp) < dt / 2 for tp in push_times):
        th_d += a.push * rng.choice([-1, 1])

    # --- sensors ---
    acc_lin = 0.0 if k == 0 else (v - v_prev) / dt
    bias += bias_walk * rng.standard_normal()
    gyro = th_d + bias + gyro_sigma * rng.standard_normal()
    acc = th + acc_couple * acc_lin / g + acc_sigma * rng.standard_normal()

    # --- Kalman filter ---
    if a.no_kf:
        est = acc
    else:
        xk = A @ xk + B * gyro
        P = A @ P @ A.T + Q
        y = acc - xk[0]
        S = P[0, 0] + a.r
        K = P[:, 0] / S
        xk = xk + K * y
        P = (np.eye(2) - np.outer(K, [1, 0])) @ P
        est = xk[0]

    if a.ideal:
        est, rate = th, th_d
    else:
        rate = gyro - (0.0 if a.no_kf else xk[1])   # D-term from bias-corrected gyro, not a noisy difference

    # --- PID on tilt (drive wheels under the falling body) ---
    err = est - 0.0
    deriv = rate
    u_raw = a.kp * err + a.ki * integ + a.kd * deriv
    u = np.clip(u_raw, -1, 1)
    if u == u_raw:
        integ += err * dt
    u = np.round(u * levels) / levels

    # --- dynamics (nonlinear pendulum on accelerating base) ---
    v_prev = v
    v += (K_m * u - v) / tau * dt
    acc_base = (v - v_prev) / dt
    th_dd = (g / L) * np.sin(th) - (acc_base / L) * np.cos(th)
    th_d += th_dd * dt
    th += th_d * dt
    x_pos += v * dt

    for key, val in zip(keys, [th, est, acc, u, x_pos, bias, xk[1]]):
        log[key][k] = val

    if abs(th) > np.radians(45):
        fell_at = t[k]
        break

# ---------------- report ----------------
m = ~np.isnan(log["th"])
if fell_at:
    print(f"FELL OVER at t = {fell_at:.2f} s")
else:
    print(f"Survived {T:.0f} s and {len(push_times)} pushes")
print(f"RMS tilt:            {np.degrees(np.sqrt(np.nanmean(log['th']**2))):.2f} deg")
print(f"Max tilt:            {np.degrees(np.nanmax(np.abs(log['th']))):.2f} deg")
print(f"RMS estimate error:  {np.degrees(np.sqrt(np.nanmean((log['est']-log['th'])**2))):.2f} deg")
print(f"Wandered:            {np.nanmax(np.abs(log['x']))*100:.0f} cm")

fig, ax = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
ax[0].plot(t[m], np.degrees(log["acc"][m]), ".", ms=1, alpha=0.3, label="accel angle")
ax[0].plot(t[m], np.degrees(log["th"][m]), label="true tilt")
ax[0].plot(t[m], np.degrees(log["est"][m]), label="estimate")
for tp in push_times:
    ax[0].axvline(tp, c="gray", ls=":", lw=0.8)
ax[0].set_ylabel("tilt [deg]"); ax[0].set_ylim(-30, 30); ax[0].legend(fontsize=8, loc="upper right")
ax[1].plot(t[m], log["duty"][m]); ax[1].set_ylabel("PWM duty")
ax[2].plot(t[m], log["x"][m] * 100); ax[2].set_ylabel("position [cm]")
ax[3].plot(t[m], log["bias"][m], label="true bias"); ax[3].plot(t[m], log["bias_est"][m], label="KF bias")
ax[3].set_ylabel("gyro bias"); ax[3].set_xlabel("time [s]"); ax[3].legend(fontsize=8)
title = f"Kp={a.kp} Ki={a.ki} Kd={a.kd}  R={a.r:g}" + ("  [NO KF]" if a.no_kf else "")
title += f"   -> FELL at {fell_at:.2f}s" if fell_at else "   -> survived"
fig.suptitle(title); fig.tight_layout(); fig.savefig("balance_bot.png", dpi=110)
print("saved balance_bot.png")

# ---------------- optional animation ----------------
if a.gif:
    from matplotlib.animation import FuncAnimation, PillowWriter
    idx = np.where(m)[0][::8]                       # 25 fps
    fig2, ax2 = plt.subplots(figsize=(6, 3.5))
    ax2.set_xlim(-0.6, 0.6); ax2.set_ylim(-0.05, 0.3); ax2.set_aspect("equal")
    ax2.axhline(0, c="k", lw=1)
    body, = ax2.plot([], [], lw=6, c="tab:blue", solid_capstyle="round")
    wheel = plt.Circle((0, r_w), r_w, fc="none", ec="k", lw=2); ax2.add_patch(wheel)
    txt = ax2.text(-0.58, 0.27, "", fontsize=9)

    def draw(i):
        cx = log["x"][i] - log["x"][idx[0]]
        cx = (cx + 0.5) % 1.0 - 0.5                 # wrap so it stays in view
        th_i = log["th"][i]
        wheel.center = (cx, r_w)
        body.set_data([cx, cx + 2 * L * np.sin(th_i)], [r_w, r_w + 2 * L * np.cos(th_i)])
        txt.set_text(f"t={t[i]:.1f}s  tilt={np.degrees(th_i):+.1f}°")
        return body, wheel, txt

    FuncAnimation(fig2, draw, frames=idx, blit=True).save("balance_bot.gif", writer=PillowWriter(fps=25))
    print("saved balance_bot.gif")
