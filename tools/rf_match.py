#!/usr/bin/env python3
"""Starting values of the PA_BOOST matching and harmonic filter. Standard library only.

Optimum load of PA_BOOST: AN1200.19 table 2 gives 13.2+j6.7 (169 MHz), 13.7+j2.6 (434 MHz) and 14.0+j1.1 ohm (490 MHz).
There is no figure above 490 MHz, so 14 ohm real is an ASSUMPTION here. The board has to be tuned with a VNA.

  PA --+-- L1 --+-- (L2 || C2) --+-- 50 ohm
       (choke)  C1               C3
Parasitics: inductors Q = 45 at 868 MHz, capacitors 0.25 ohm and 0.35 nH.
"""
import cmath, itertools, math

RL, F0, BAND = 14.0, 868e6, (863e6, 893e6, 928e6)
E_L = [2.2, 2.7, 3.3, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8]
E_C = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]
w = lambda f: 2 * math.pi * f
ZL = lambda nh, f: complex(w(868e6) * nh * 1e-9 / 45 * math.sqrt(f / 868e6), w(f) * nh * 1e-9)
ZC = lambda pf, f: complex(0.25, w(f) * 0.35e-9 - 1 / (w(f) * pf * 1e-12))


def abcd(parts, f):
    a, b, c, d = 1, 0, 0, 1
    for kind, z in parts:
        if kind == "s": b, d = a * z + b, c * z + d
        else: a, c = a + b / z, c + d / z
    return a, b, c, d


def net(v, f):
    l1, c1, l2, c2, c3 = v
    trap = 1 / (1 / ZL(l2, f) + 1 / ZC(c2, f))
    return [("s", ZC(47, f)), ("s", ZL(l1, f)), ("p", ZC(c1, f)), ("s", trap), ("p", ZC(c3, f))]


def gain_db(v, f):                       # transducer gain from a 14 ohm source to 50 ohm
    a, b, c, d = abcd(net(v, f), f)
    return 10 * math.log10(4 * RL * 50 / abs(a * 50 + b + c * RL * 50 + d * RL) ** 2)


def zin(v, f):
    a, b, c, d = abcd(net(v, f), f)
    return (a * 50 + b) / (c * 50 + d)


best = []
for v in itertools.product(E_L, E_C, E_L, E_C, E_C):
    g = min(gain_db(v, f) for f in BAND)
    if g < -1.0: continue
    h2, h3 = max(gain_db(v, 2 * f) for f in BAND), max(gain_db(v, 3 * f) for f in BAND)
    best.append((g - max(0, h2 + 38) * .1 - max(0, h3 + 38) * .1, v, g, h2, h3))
best.sort(reverse=True)
for score, v, g, h2, h3 in best[:5]:
    z = zin(v, F0)
    print("L1=%.1fnH C1=%.1fpF L2=%.1fnH C2=%.1fpF C3=%.1fpF  band %.2f dB  2f %.1f dB  3f %.1f dB  Zin %.1f%+.1fj" % (*v, g, h2, h3, z.real, z.imag))


def cpwg(wd, gap, h, er):                # grounded coplanar waveguide, quasi-static, t = 0
    def K(k): 
        a, b = 1.0, math.sqrt(1 - k * k)
        while abs(a - b) > 1e-12: a, b = (a + b) / 2, math.sqrt(a * b)
        return math.pi / 2 / a
    k = wd / (wd + 2 * gap); k1 = math.tanh(math.pi * wd / 4 / h) / math.tanh(math.pi * (wd + 2 * gap) / 4 / h)
    q, q1 = K(math.sqrt(1 - k * k)) / K(k), K(math.sqrt(1 - k1 * k1)) / K(k1)
    ee = (1 + er * q / q1) / (1 + q / q1)
    return 60 * math.pi / math.sqrt(ee) / (1 / q + 1 / q1), ee


for wd in (.30, .33, .35, .38):
    print("CPWG width %.2f gap 0.20 over 0.2104 mm of FR-4 (er 4.4): %.1f ohm, er_eff %.2f" % (wd, *cpwg(wd, .2, .2104, 4.4)))
