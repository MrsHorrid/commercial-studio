"""Synthesize the original 9.6 s Sunfold score and effects. Only NumPy is required."""
import argparse
from pathlib import Path
import wave

import numpy as np

SR = 48000
FPS = 30
SAMPLES = 288 * SR // FPS
TAU = 2*np.pi


def clock(seconds):
    return np.arange(round(SR*seconds))/SR


def fade(t, attack=.005, release=.03):
    return np.minimum(t/attack, 1) * np.minimum((t[-1]-t)/release, 1)


def compose():
    score, foley = (np.zeros((SAMPLES, 2), dtype=float) for _ in range(2))
    rng = np.random.default_rng(126)
    sin, exp = np.sin, np.exp

    def place(bus, frame, mono, pan=0):
        start = round(frame*SR/FPS)
        angle = (1+pan)*np.pi/4
        n = min(len(mono), len(bus)-start)
        bus[start:start+n] += mono[:n,None]*[np.cos(angle), np.sin(angle)]

    def air(t, low, high):
        # A band of filtered wind or pencil noise with gentle edges.
        freq = np.fft.rfftfreq(len(t), 1/SR)
        roll = (1-exp(-(freq/low)**2))*exp(-(freq/high)**2)
        noise = np.fft.irfft(np.fft.rfft(rng.standard_normal(len(t)))*roll, len(t))
        return noise/max(noise.std(), .0001)

    def key(frame, midi, level, pan=0, ring=.57, soft=False):
        t = clock(min(3.5, ring*5))
        hz = 440 * 2**((midi-69)/12)
        phase = TAU*hz*t + .15*(1-exp(-48*t))
        y = sin(phase)+.25*sin(phase*1.002+.19)
        y += .28*sin(2.004*phase)*exp(-3*t)+.13*sin(3.02*phase)*exp(-10*t)
        if not soft:
            y += .17*sin(4.16*phase)*exp(-24*t)+.063*air(t, 650, 4100)*exp(-84*t)
        y *= exp(-t/ring)*fade(t, .029 if soft else .002, .085)
        place(score, frame, level*y, pan)

    def swell(frame, chord, span):
        t = clock(span/FPS)
        for k, note in enumerate(chord):
            hz = 440*2**((note-69)/12)
            for side in (-1, 1):
                phase = TAU*hz*t*(1+side*.0018) + .17*sin(TAU*(.83+.07*k)*t) + rng.uniform(0,TAU)
                body = sin(phase) + .24*sin(2*phase+.41)+.084*sin(3*phase)
                env = np.sin(np.pi*t/(t[-1]+1/SR))**.84
                place(score, frame, .040*body*env*fade(t,.02,.05), .65*side)

    # A 100 bpm pulse. The unfinished question falls a third, then answers up.
    for event in [
        (0,50,.26,-.08,.75), (1.5,57,.12,.11), (5,73,.14,-.14), (18,69,.23,-.06),
        (36,66,.115,.21), (45,64,.108,-.13),
        (54,47,.24,0,.9), (55,62,.12,-.34), (63,66,.14,-.21), (72,69,.14,.02),
        (81,73,.15,.13), (90,76,.18,.3), (99,81,.085,.44), (108,69,.12,.28),
        (108.6,57,.18,-.13,.38),
        (144,43,.29,0,1.1,True), (145,50,.18,-.23,1.05,True), (147,59,.09,.33),
        (153,62,.12,-.35), (162,69,.17,-.14,1.06), (171,74,.14,.22,.88),
        (180,78,.14,.37,.82), (189,76,.105,-.1), (198,57,.19,.05,.8,True),
        (199,73,.15,.16), (216,69,.18,-.3), (216.5,64,.11,.23), (225,61,.09,-.23),
        (243,50,.26,0,.76), (244,57,.11,.2), (245,66,.108,-.31), (247,69,.175,-.13),
        (255,74,.217,.19,.65), (256,78,.073,.33,.43)
    ]:
        key(*event)
    swell(0,[50,57,64,66],68)
    swell(49,[47,54,59,62],74)
    swell(130,[43,50,57,59,66],83)
    swell(185,[45,52,59,61,64],55)
    swell(239,[50,57,62,66],49)

    # Pencil sweeps, a spring-loaded dial, then one last positive detent.
    for frame in [21, 90, 188]:
        t = clock(.42)
        a = (.58+.17*sin(181*t)+.17*sin(66*t)+.08*sin(1011*t))
        rub = a*air(t, 1700, 4900)*(.15+np.sin(np.pi*t/.42))*fade(t,.012,.08)
        tip = air(t, 410, 950)*exp(-95*t)*fade(t,.001)
        place(foley, frame, .019*rub+.048*tip, -.38)
    for i, frame in enumerate([54,67,69,71,73,75.5,78,81,85,90,97,105,132,243]):
        t = clock(.122)
        hz = 980+i*26
        click = (air(t,1200,5400)*.31+sin(TAU*hz*t)+.54*sin(TAU*hz*.44*t))
        level = .20 if i in [0,11,12,13] else .083
        place(foley, frame, level*click*exp(-t*88)*fade(t,.0005), .19+.22*sin(i*.65))

    # Quiet just before entering the dial. Air fills the aperture on frame 144.
    for frame, span, peak, level, pan in [(42,20,12,.041,.16),(126,30,19,.069,.20),
                                           (144,88,18,.029,-.62),(150,81,49,.023,.66),(222,25,15,.057,-.11)]:
        t = clock(span/FPS)
        q = np.where(t<peak/FPS,t*FPS/peak,(span-t*FPS)/(span-peak))
        wind = .48*air(t,185,740)+.19*air(t,1050,4300)+.69*air(t,80,300)
        place(foley,frame,level*wind*q**1.32*fade(t),pan)
    t = clock(1.12)
    place(foley,144,.22*sin(TAU*(57*t+1.7*(1-exp(-27*t))))*exp(-5.7*t)*fade(t,.009))
    for frame, freq, pan in [(167,1800,.5),(173,1570,.41),(207,1620,-.28)]:
        t = clock(.165)
        chirp = sin(TAU*(freq*t+1480*t*t+3*sin(30*t)))
        place(foley,frame,.016*chirp*sin(np.pi*t/.165)**2,pan)

    # Room reflections and a short cross-channel return on the tuned instruments.
    dry = score.copy()
    for ms, gain in [(27,.092),(46,.085),(82,.054),(130,.042),(195,.035),(300,.057),(450,.028)]:
        n = round(ms*SR/1000)
        score[n:] += dry[:-n,::-1]*gain
    window = fade(np.arange(SAMPLES)/SR,.005,.32)[:,None]
    mix = (score+foley)*window
    both = np.tanh(1.43*mix)
    return .64*both/np.max(np.abs(both))


def write(destination):
    audio = compose()
    with destination.open("xb") as target, wave.open(target, "wb") as wav:
        wav.setparams((2, 2, SR, SAMPLES, "NONE", "not compressed"))
        wav.writeframes(np.rint(audio*32767).astype("<i2").tobytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path, help="New stereo WAV file")
    path = p.parse_args().destination
    if path.suffix.lower() != ".wav":
        p.error("Choose a new .wav file.")
    try:
        write(path)
    except OSError as e:
        p.error(str(e))
