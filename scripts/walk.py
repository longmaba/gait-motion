"""Generate a periodic walk in metres. See SKILL.md for the rig adapter contract.

World axes: X to the walker's left, Y up, Z forward. A clip starts at left
heel strike and lasts 32/30 seconds. Matrices multiply column vectors.
Requires NumPy and SciPy. No network access, renderer or DCC required.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicHermiteSpline, CubicSpline, PchipInterpolator
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

CYCLE = 32 / 30
TOE_OFF = 19
SIDES = ("L", "R")


def xyz(pitch=0.0, yaw=0.0, roll=0.0):
    return Rotation.from_euler("xyz", [pitch, yaw, roll], degrees=True).as_matrix()


def direction(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def spine_share(pelvis, thorax, fraction):
    """Return an absolute frame at a cumulative fraction of trunk counterrotation."""
    pelvis, thorax = np.asarray(pelvis), np.asarray(thorax)
    d = Rotation.from_matrix(pelvis.T @ thorax)
    return pelvis @ Rotation.from_rotvec(d.as_rotvec() * fraction).as_matrix()


def knee(hip, ankle, pole, upper, lower):
    """Two spheres intersect in a circle. Choose the point facing the pole."""
    axis = direction(ankle - hip)
    length = np.linalg.norm(ankle - hip)
    if not abs(upper - lower) < length < upper + lower + 1e-7:
        raise ValueError("Unreachable ankle. Check metres, shoe axes and stride.")
    along = (upper**2 + length**2 - lower**2) / (2 * length)
    bend = direction(pole - axis * (pole @ axis))
    return hip + along * axis + np.sqrt(max(0, upper**2 - along**2)) * bend


def _curve(x, anchors):
    """Periodically extend the data before interpolating to share both end slopes."""
    t, a = np.array(anchors).T
    return PchipInterpolator(np.r_[t[-2] - 32, t, 32 + t[1]], np.r_[a[-2], a, a[1]])(x)


def _sole_height(points, pitch):
    # Positive pitch about X points toes down. Sole can be a dense cloud.
    angle = np.radians(pitch)
    return np.max(
        -np.cos(angle[:, None]) * points[:, 1] + np.sin(angle[:, None]) * points[:, 2],
        axis=1,
    )


def _rocker(points, pitch, dt):
    # At the instantaneous contact, horizontal velocity is zero. Integrate
    # the SAME material point over each tiny arc even when the pivot changes.
    a = np.radians(pitch)
    mid = (a[1:] + a[:-1]) / 2
    height = _sole_height(points, np.degrees(mid))
    advance = 2 * np.sin(np.diff(a) / 2) * height
    return np.r_[0.0, np.cumsum(advance)][::dt]


def _floor(points, pitch, u, side, stride, width, yaw, reach, scale):
    # Track in a frame that translates with the walker. Plant from 0 to 19.
    n = len(u)
    step = int(TOE_OFF * n / 32)
    tc = np.arange(step * 8 + 1) * 32 / n / 8
    arc = _rocker(points, pitch(tc), 8)
    f = np.radians(yaw)
    planted = np.column_stack(
        [
            side * width / 2 + np.sin(f) * (arc - arc[step // 2]),
            reach - stride * u[: step + 1] / 32 + np.cos(f) * arc,
        ]
    )
    # A small outward sweep keeps the swinging boot clear of its partner.
    x = CubicSpline(
        [19, 23.8, 27.2, 32],
        [
            planted[-1, 0],
            side * (width / 2 + 0.024 * scale),
            side * (width / 2 + 0.010 * scale),
            planted[0, 0],
        ],
        bc_type=(
            (1, (planted[-1, 0] - planted[-2, 0]) * n / 32),
            (1, (planted[1, 0] - planted[0, 0]) * n / 32),
        ),
    )
    # Shape the swing from heel departure through passing to heel contact.
    z = CubicHermiteSpline(
        [19, 20.8, 23.4, 26, 29.9, 32],
        [
            planted[-1, 1],
            planted[-1, 1] - 0.004 * scale,
            -0.174 * scale,
            0.045 * scale,
            reach + 0.043 * scale,
            reach,
        ],
        [
            (planted[-1, 1] - planted[-2, 1]) * n / 32,
            0.022 * scale,
            0.076 * scale,
            0.086 * scale,
            0.013 * scale,
            (planted[1, 1] - planted[0, 1]) * n / 32,
        ],
    )
    swing = u[step + 1 :]
    path = np.vstack((planted, np.column_stack([x(swing), z(swing)])))
    return np.column_stack([path[:, 0], _sole_height(points, pitch(u)), path[:, 1]])


def _smooth_height(raw, ceiling, weight):
    """Smooth periodic accelerations subject to reach of BOTH legs."""
    n = len(raw)
    eye = np.eye(n)
    d = np.roll(eye, 1, axis=0) + np.roll(eye, -1, axis=0) - 2 * eye
    penalty = (n / 64) ** 4 * 38 * d.T @ d
    h = np.diag(weight) + penalty
    rhs = raw * weight
    # Only run the bounded fit if the unconstrained optimum would overextend a leg.
    y = np.linalg.solve(h, rhs)
    if (y > ceiling).any():

        def cost(x):
            residual = h @ x - rhs
            return 0.5 * (x @ (residual - rhs)), residual

        fit = minimize(
            cost,
            np.minimum(y, ceiling),
            jac=True,
            method="L-BFGS-B",
            bounds=[(None, c) for c in ceiling],
            options={"gtol": 1e-9, "ftol": 1e-14, "maxiter": 2000},
        )
        if not fit.success and np.max(np.abs(fit.jac[y < ceiling]), initial=0) > 0.001:
            raise ValueError(f"Pelvis fit failed ({fit.message}). Check the profile.")
        y = fit.x
    return y


def _bend(u):
    return np.radians(
        _curve(
            u,
            [
                (0, 5),
                (1, 9),
                (3, 16),
                (5, 16),
                (8, 10),
                (11, 5),
                (13, 6),
                (15, 10),
                (16, 14),
                (17, 21),
                (19, 44),
                (21, 57),
                (23, 63),
                (25, 54),
                (27, 31),
                (29, 11),
                (31, 5),
                (32, 5),
            ],
        )
    )


def _ease_stride(center, ceiling, sides, scale):
    """Fair the knee, ankle and pelvis trajectories together without unlocking support.

    Height changes of even 1 mm matter near full extension. Optimize one pelvis
    height per sample and move the swinging ankle in the sagittal plane. All
    support positions remain fixed. Scale accelerations to the same timebase at
    every sample rate. The seam is an interior point of the periodic stencil.
    """
    n = len(center)
    factor = (n / 64) ** 4
    seed = np.vstack(
        [center[:, 1]] + [values[2][:, j] for values in sides.values() for j in (1, 2)]
    )
    mask = np.zeros_like(seed, dtype=bool)
    mask[0] = True
    bounds = np.full_like(seed, -np.inf)
    rows = []
    for slot, (u, h, anchor, foot, goal, upper, lower, sign) in enumerate(
        sides.values()
    ):
        j = 1 + slot * 2
        flying = u > TOE_OFF
        mask[j : j + 2, flying] = True
        # Some air under the moving sole, including the samples adjacent to contact.
        clearance = (
            _curve(
                u,
                [
                    (0, 0),
                    (19, 0),
                    (21.8, 0.035),
                    (24, 0.026),
                    (26.7, 0.014),
                    (29.5, 0.012),
                    (32, 0),
                ],
            )
            * scale
        )
        bounds[j] = anchor[:, 1] + clearance
        seed[j] += np.maximum(clearance, center[:, 1] - goal) * flying
        horizontal_sq = (h[:, 0] - anchor[:, 0]) ** 2
        cross = 2 * upper * lower
        const = horizontal_sq - upper**2 - lower**2
        rows.append((j, h, const, cross, _bend(u)))
    hi = np.full_like(seed, np.inf)
    hi[0] = ceiling

    def accel(x):
        return np.roll(x, 1, axis=-1) + np.roll(x, -1, axis=-1) - 2 * x

    def energy(v):
        x = seed.copy()
        x[mask] = v
        diff = x - seed
        # Prefer the previous arcs, especially the prescribed stride and swing speed.
        weight = np.array([1.4, 0.45, 1.0, 0.45, 1.0])[:, None]
        smooth = np.array([28.0, 16.0, 8.0, 16.0, 8.0])[:, None] * factor
        d2 = accel(x)
        e = (weight * diff**2 + smooth * d2**2).sum()
        grad = weight * diff + smooth * accel(d2)
        for j, h, const, cross, wanted in rows:
            y = x[0] + h[:, 1] - x[j]
            z = h[:, 2] - x[j + 1]
            cosine = (y**2 + z**2 + const) / cross
            # Continue linearly past the near-straight limit during line search.
            c = np.clip(cosine, -0.98, 0.99755)
            deriv = -1 / np.sqrt(1 - c * c)
            theta = np.arccos(c) + deriv * (cosine - c)
            d = theta - wanted
            k = 0.00042 * scale**2
            ka = 0.094 * factor * scale**2
            flex = np.minimum(theta - 0.083, 0.0)
            d2k = accel(theta)
            e += (k * d * d + ka * d2k * d2k + 0.045 * flex**2).sum()
            ds = (k * d + ka * accel(d2k) + 0.045 * flex) * deriv * (2 / cross)
            grad[0] += ds * y
            grad[j] -= ds * y
            grad[j + 1] -= ds * z
        return 0.5 * e, grad[mask]

    result = minimize(
        energy,
        seed[mask],
        jac=True,
        method="L-BFGS-B",
        bounds=list(zip(bounds[mask], hi[mask])),
        options={"maxiter": 4500, "gtol": 1e-6, "ftol": 1e-12},
    )
    if not result.success:
        raise ValueError(f"Motion fit failed ({result.message}). Check the profile.")
    seed[mask] = result.x
    center[:, 1] = seed[0]
    for slot, values in enumerate(sides.values()):
        j = 1 + 2 * slot
        values[2][:, 1:3] = seed[j : j + 2].T


def generate(profile, samples=64):
    """Return samples in [0,1). Append frame 0 at CYCLE for a closed loop."""
    if samples not in (32, 64, 128):
        raise ValueError("Use 32, 64 or 128 samples per stride.")
    for name in SIDES:
        spec = profile[name]
        pts = np.asarray(spec["sole"], dtype=float)
        if (
            pts.ndim != 2
            or pts.shape[1] != 3
            or len(pts) < 2
            or not np.isfinite(pts).all()
        ):
            raise ValueError(
                "Each sole requires finite ankle-relative [x,y,z] samples."
            )
        if min(spec["upper"], spec["lower"]) <= 0 or pts[:, 1].min() >= 0:
            raise ValueError("Use positive leg lengths and negative sole heights.")
    scale = sum(profile[s]["upper"] + profile[s]["lower"] for s in SIDES) / 1.54
    stride = profile.get("stride", 1.22 * scale)
    width = profile.get("width", 0.132 * scale)
    hip_width = profile.get("hips", 0.154 * scale)
    amplitude = profile.get("amplitude", 1.0)
    if min(stride, width, hip_width, amplitude) <= 0:
        raise ValueError("Stride, both widths and movement amplitude must be positive.")
    t = np.arange(samples) * 32 / samples
    angle = 2 * np.pi * t / 32

    def standing_height(side):
        segment = profile[side]
        return (
            segment["upper"]
            + segment["lower"]
            - np.min(np.asarray(segment["sole"])[:, 1])
        )

    difference = (standing_height("L") - standing_height("R")) / hip_width
    roll_bias = profile.get(
        "bias", np.degrees(np.arcsin(np.clip(difference, -0.18, 0.18)))
    )
    hips = np.array(
        [
            xyz(
                0.3 - 0.45 * np.sin(2 * a),
                -4.8 * amplitude * np.cos(a + 0.15),
                roll_bias + 3.4 * np.cos(a - 6 * np.pi / 16),
            )
            for a in angle
        ]
    )
    center = np.column_stack(
        [
            0.026 * scale * np.cos(angle - 5 * np.pi / 16),
            np.zeros(samples),
            -0.003 * scale * np.sin(2 * angle),
        ]
    )
    ceiling = np.full(samples, np.inf)
    target = np.zeros(samples)
    confidence = np.zeros(samples)
    sides = {}
    for sign, label in ((1, "L"), (-1, "R")):
        p = profile[label]
        upper, lower = p["upper"], p["lower"]
        points = np.asarray(p["sole"], dtype=float)
        yaw = p.get("yaw", sign * 4.5)
        reach = p.get("reach", stride * 0.21)
        k = 0 if sign == 1 else samples // 2
        u = np.roll(t, k)
        heel = p.get("heel", 15)
        lift = p.get("lift", 46)
        # One clamped cubic spans heel lift, swing and heel lowering. Its
        # acceleration stays continuous through toe release and the loop.
        roll = CubicSpline(
            [11, 13, 15, 16, 17.5, 19, 21, 23, 25, 27, 29, 31, 32, 34.15, 35.5],
            [
                0,
                1.8,
                6,
                10,
                21,
                lift * 0.827,
                lift + 5,
                42,
                23,
                2,
                -10,
                -heel - 3,
                -heel,
                -heel * 0.21,
                0,
            ],
            bc_type="clamped",
        )

        def pitch(q, roll=roll):
            return np.where(
                (q > 3.5) & (q < 11), 0.0, roll(np.where(q < 11, q + 32, q))
            )

        ankle = np.roll(
            _floor(points, pitch, t, sign, stride, width, yaw, reach, scale), k, axis=0
        )
        h = center + hips[:, :, 0] * (sign * hip_width * 0.5)
        plan = np.sum((ankle[:, [0, 2]] - h[:, [0, 2]]) ** 2, axis=1)

        def rise(flexion, a=upper, b=lower, horizontal=plan):
            r2 = a * a + b * b + 2 * a * b * np.cos(np.radians(flexion)) - horizontal
            if np.min(r2) <= 0:
                raise ValueError("Ankle too far from hip. Reduce stride or check axes.")
            return np.sqrt(r2)

        bend = np.degrees(_bend(u))
        goal = ankle[:, 1] + rise(bend) - h[:, 1]
        weight = np.where(u < 16, 1.0, np.where(u <= TOE_OFF, 0.2, 0.0))
        target += weight * goal
        confidence += weight
        limit = ankle[:, 1] + rise(4.8) - h[:, 1]
        ceiling = np.minimum(ceiling, np.where(u <= TOE_OFF, limit, np.inf))
        foot = np.array([xyz(yaw=yaw) @ xyz(a) for a in pitch(u)])
        sides[label] = (u, h, ankle, foot, goal, upper, lower, sign)
    center[:, 1] = _smooth_height(target / confidence, ceiling, confidence)
    _ease_stride(center, ceiling, sides, scale)
    output = []
    for i, (q, a) in enumerate(zip(t, angle)):
        chest = xyz(
            3.2 + 0.62 * np.sin(2 * a + 0.18),
            4.4 * amplitude * np.cos(a - 0.16),
            -1.75 * np.sin(a + 0.3),
        )
        head = xyz(
            -0.4 + 0.42 * np.cos(2 * a - 0.6),
            0.95 * np.cos(a - 0.48),
            -0.6 * np.sin(a + 0.62),
        )
        row = dict(phase=q / 32, pelvis=center[i], hips=hips[i], chest=chest, head=head)
        for label, (u, h, ankle, foot, goal, upper, lower, sign) in sides.items():
            hip = h[i].copy()
            hip[1] += center[i, 1]
            pivot = ankle[i].copy()
            if u[i] > TOE_OFF:
                max_span = np.hypot(
                    upper + lower * np.cos(np.radians(5)), lower * np.sin(np.radians(5))
                )
                plan_sq = np.sum((hip[[0, 2]] - pivot[[0, 2]]) ** 2)
                min_y = hip[1] - np.sqrt(max(0.0, max_span**2 - plan_sq))
                pivot[1] = max(pivot[1], min_y)
            pole = foot[i, :, 0]
            pole = np.cross(pole, hip - pivot)
            joint = knee(hip, pivot, pole, upper, lower)
            arm_swing = -sign * np.cos(a - 0.19)
            arm = [
                -5.4 + 16.2 * amplitude * arm_swing,
                19.5 - 9.5 * sign * np.cos(a - 0.53),
                8.8 - 1.8 * sign * np.sin(a - 0.33),
                3.7 * amplitude * arm_swing,
                4.5 * sign * np.sin(a - 0.47),
            ]
            row[label] = dict(
                hip=hip,
                knee=joint,
                ankle=pivot,
                foot=foot[i],
                arm=arm,
                contact=bool(u[i] <= TOE_OFF),
            )
        output.append(row)
    return output


def metrics(profile, frames):
    """Inspect support, bone lengths and motion before binding to a rig."""
    result = {}
    for label in SIDES:
        p = profile[label]
        points = np.asarray(p["sole"])
        hip, joint, ankle, foot = [
            np.array([f[label][k] for f in frames])
            for k in ("hip", "knee", "ankle", "foot")
        ]
        floor = np.array([a[1] + (points @ r[1]).min() for a, r in zip(ankle, foot)])
        contact = np.array([r[label]["contact"] for r in frames])
        a, b = joint - hip, ankle - joint
        angles = np.degrees(
            np.arccos(np.clip(np.sum(direction(a) * direction(b), axis=1), -1, 1))
        )
        error = max(
            abs(np.linalg.norm(a, axis=1) - p["upper"]).max(),
            abs(np.linalg.norm(b, axis=1) - p["lower"]).max(),
        )
        result[label] = dict(
            max_bone_error_mm=float(error * 1000),
            max_contact_error_mm=float(abs(floor[contact]).max() * 1000),
            swing_min_mm=float(floor[~contact].min() * 1000),
            knee_degrees=[float(angles.min()), float(angles.max())],
        )
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("profile", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--samples", choices=(32, 64, 128), type=int, default=64)
    args = ap.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    frames = generate(profile, args.samples)
    stats = metrics(profile, frames)
    data = dict(duration=CYCLE, frames=frames, metrics=stats)
    args.out.write_text(
        json.dumps(data, default=lambda x: x.tolist(), allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
