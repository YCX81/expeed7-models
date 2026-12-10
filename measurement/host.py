# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Score thresholds the camera's host code applies to detector records (Z6III C2.01,
read from the camera's candidate-admission code).
'search' = no subject of that type tracked yet; 'track' = a matching subject is tracked.
Per job: (thresholds per class, minimum box extent per class)."""
EYE = 801          # the detector's own stored eye threshold, delivered with each result
HOST = {
    '744': dict(search=[800, 800, EYE, EYE, 800, 800], track=[800] * 6,
                search_flag=[600, 800, EYE, EYE, 600, 400], extent=[8, 16, 1, 1, 8, 8]),
    '700': dict(search=[300, 600, 600], track=[300, 600, 600], extent=[8, 8, 8]),
    '740': dict(search=[900, 900, EYE, EYE, EYE, EYE, 800, 800, EYE, EYE], track=[800] * 10,
                extent=[8, 8, 1, 1, 1, 1, 8, 8, 1, 1]),
    '750': dict(search=[950] * 8, track=[800] * 8, extent=[8] * 8),
    '754': dict(search=[950] * 3, track=[800] * 3, extent=[8] * 3),
}


def admitted(job, x, mode='search'):
    """x = [cx, cy, w, h, rank, cls]"""
    h = HOST[job]
    c = min(int(x[5]), len(h[mode]) - 1)
    return x[4] >= h[mode][c] and max(x[2], x[3]) >= h['extent'][c]

# The two Auto-mode detectors (XM6), Subject detection = Auto. Eye classes use the threshold
# delivered with the result (taken as the stored 801).
HOST['auto_animal'] = dict(search=[950, 950, EYE, EYE, EYE, EYE, 950, 950, EYE, EYE], track=[800] * 10,
                           extent=[8, 8, 1, 1, 1, 1, 8, 8, 1, 1])
HOST['auto_vehicle'] = dict(search=[950] * 8, track=[800] * 8, extent=[8] * 8)
