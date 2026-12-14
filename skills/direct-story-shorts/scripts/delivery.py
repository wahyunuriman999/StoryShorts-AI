"""Optional Indonesian demo voice direction. Preserve the sample clock for visemes."""

import numpy as np
from scipy import signal


def direct_voice(wave, rate, role, line, mood, *, hz=None, contour=None):
    import parselmouth
    from parselmouth.praat import call

    # PSOLA follows voiced sections only. Keep formants and original timing.
    x = np.asarray(wave, dtype=np.float64)
    snd = parselmouth.Sound(x, sampling_frequency=rate)
    manip = call(snd, "To Manipulation", 0.01, 80, 475)
    pitch = call(manip, "Extract pitch tier")
    n = call(pitch, "Get number of points")
    if n < 3:
        return x
    points = np.array(
        [
            (
                call(pitch, "Get time from index", j),
                call(pitch, "Get value at index", j),
            )
            for j in range(1, n + 1)
        ]
    )
    median = np.median(points[:, 1])
    # Retain differences between takes while anchoring each register.
    target = hz or {"A": 132, "L": 220, "B": 275}[role]
    ratio = np.clip((target / median) ** 0.83, 0.61, 1.12)
    pts = (points[:, 0] - points[0, 0]) / (points[-1, 0] - points[0, 0])
    shape = {
        "hope": [0.0, 0.6, 0.3, -0.8],
        "smile": [0.17, 1.5, 0.4, -0.88],
        "worry": [0.2, 0.63, -0.32, -1.1],
        "sad": [-0.6, -0.1, -1, -1.85],
        "shock": [0.5, 2.4, 1.0, -0.4],
    }[mood]
    if line.endswith("?"):
        shape[-1] = 1.42
    elif line.endswith("!"):
        shape[1] += 1.1
    if contour is not None:
        if not 2 <= len(contour) <= 12 or not all(-8 <= d <= 8 for d in contour):
            raise ValueError("Contour must contain 2 to 12 semitone offsets in [-8,8]")
        curve = np.interp(pts, np.linspace(0, 1, len(contour)), contour)
    else:
        curve = np.interp(pts, [0, 0.28, 0.72, 1], shape)
    values = np.clip(
        median * ratio * (points[:, 1] / median) ** 0.88 * 2 ** (curve / 12), 84, 435
    )
    call(pitch, "Remove points between", 0, snd.duration)
    for (sec, _), f in zip(points, values):
        call(pitch, "Add point", sec, f)
    call([pitch, manip], "Replace pitch tier")
    y = call(manip, "Get resynthesis (overlap-add)").values[0]
    y = np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]
    # Smooth soft high frequencies, add chest resonance for the older character.
    if role == "A":
        body = signal.butter(2, [145, 610], "bandpass", fs=rate, output="sos")
        y += signal.sosfiltfilt(body, y) * 0.28
    y = signal.sosfiltfilt(signal.butter(2, 76, "highpass", fs=rate, output="sos"), y)
    gain = np.sqrt(x.dot(x) / max(y.dot(y), 1.0e-8))
    return y * min(gain, 1.45)
