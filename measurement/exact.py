# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Half-precision arithmetic for the PCNN runner, written from the numerical
profile documented with the public resource744 reproduction (docs: products
rounded toward zero to half with subnormals flushed to signed zero; balanced
16-lane tree; adder with four guard bits, magnitude alignment without sticky,
round toward zero, flush; zero takes the sign of the larger operand, the second
on a tie; bias first; activation negative branch scaled by a power of two with
flush before the final truncation). Independent implementation; checked bit for
bit against that project's published hardware-replay fixtures (check_exact.py).
"""
import numpy as np, torch
import runner

TINY = 2.0 ** -14


def rtz_half(x):
    """float64 array -> nearest half toward zero, returned as float64."""
    with np.errstate(over='ignore'):
        h = x.astype(np.float16)
    big = np.abs(h.astype(np.float64)) > np.abs(x)
    if big.any():
        u = h.view(np.uint16).copy()
        u[big] -= 1
        h = u.view(np.float16)
    return h.astype(np.float64)


def ftz(y):
    small = np.abs(y) < TINY
    if small.any():
        y = np.where(small, np.copysign(0.0, y), y)
    return y


def add_half(a, b):
    """a, b: float64 arrays holding half values. Returns float64 holding half values."""
    a, b = np.broadcast_arrays(a, b)
    ua = a.astype(np.float16).view(np.uint16).astype(np.int64)
    ub = b.astype(np.float16).view(np.uint16).astype(np.int64)
    ea = np.maximum(ua >> 10 & 31, 1)
    eb = np.maximum(ub >> 10 & 31, 1)
    e = np.maximum(ea, eb)

    def mag(u, d):
        m = ((u & 1023) | np.where(u & 0x7c00, 1024, 0)) << 4
        v = m >> d
        return np.where(u & 0x8000, -v, v)
    n = mag(ua, e - ea) + mag(ub, e - eb)
    val = np.ldexp(n.astype(np.float64), (e - 29).astype(np.int64))
    z = ftz(rtz_half(val))
    zero = z == 0
    if zero.any():
        first = np.abs(a) > np.abs(b)
        sign = np.where(first, a, b)
        z = np.where(zero, np.copysign(0.0, sign), z)
    return z


class ExactNet(runner.Net):
    def dot(self, w, x):
        wn = w.numpy().astype(np.float64)
        xn = x.numpy().astype(np.float64)
        z = ftz(rtz_half(wn[None, :, :, None, None] * xn[:, None, :, :, :]))
        while z.shape[2] > 1:
            z = add_half(z[:, :, 0::2], z[:, :, 1::2])
        return z[:, :, 0]

    def add(self, a, b):
        a = a.numpy().astype(np.float64) if torch.is_tensor(a) else a
        return add_half(a, b)

    def activate(self, acc, batch):
        s = self.leak[batch].numpy().astype(np.float64)
        neg = ftz(acc * s)
        y = np.where((acc < 0) & (s != 1.0), neg, acc)
        return torch.from_numpy(rtz_half(y).astype(np.float32))
