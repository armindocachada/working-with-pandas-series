"""Finite-wing classroom model for the v3 series. See Model notes.md for limits.
Units are SI. Harmonics are evaluated on the half wing using mirror symmetry.
"""
from functools import lru_cache
from math import pi, radians
import numpy as np

NAMES = ["Rectangular", "Tapered", "Elliptical"]
KEYS = ["R01", "T01", "E01"]
SPAN, AREA, RHO = 1.6, .32, 1.225
AR = SPAN**2 / AREA
A0, ZERO_LIFT_DEG = 2*pi, -2.0
MODES = 64


def chord(k, z):
    """Chord at absolute span fraction z in [0,1]. Integral gives the same area."""
    shape = [np.ones_like(z), 1.4 - .8*z, 4/pi*np.sqrt(1-z*z)][k]
    return AREA/SPAN * shape


@lru_cache(None)
def wing(k, modes=MODES):
    """Return lift slope per radian and inviscid span efficiency, without fitting drag."""
    theta = (np.arange(1, modes+1) * (pi / (2*modes)))[:, None]
    odd = np.arange(1, 2*modes, 2)
    c = chord(k, np.cos(theta))
    # Prandtl lifting line for an untwisted symmetric planform, unit incidence in radians.
    matrix = np.sin(theta * odd) * (4*SPAN / (A0*c) + odd / np.sin(theta))
    harmonics = np.linalg.solve(matrix, np.ones(modes))
    slope = pi*AR*harmonics[0]
    efficiency = harmonics[0]**2 / np.sum(odd * harmonics**2)
    return float(slope), float(efficiency)


def q_area(speed):
    return .5*RHO*speed**2*AREA


def forces(k, speed, cl):
    """One idealized operating point. The profile drag law is a shared assumption."""
    slope, efficiency = wing(k)
    qS = q_area(speed)
    profile = qS * (.016 + .006*cl**2)
    induced = qS * cl**2 / (pi*AR*efficiency)
    return dict(lift_n=qS*cl, drag_n=profile+induced, profile_n=profile,
                induced_n=induced, angle_deg=ZERO_LIFT_DEG+cl/slope*180/pi)


def reading(k, speed, angle, lift_draw, drag_draw):
    """Synthetic readings. Apply identical uncertainty rules across shapes."""
    cl = wing(k)[0] * radians(angle - ZERO_LIFT_DEG)
    values = forces(k, speed, cl)
    lift, drag = values["lift_n"], values["drag_n"]
    lift += (abs(lift)*.003 + .012)*lift_draw
    drag += (drag*.006 + .003)*drag_draw
    return round(lift, 3), round(drag, 3)
