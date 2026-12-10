# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Extract the animal / vehicle postprocess tables from the CDNN ELF embedded in decoded Z6III C2.01 MAIN.

The ELF (5,750,024 bytes, sha256 c7787ced...) ends 8 bytes before the vehicle asset at MAIN 0x1DAD2D0.
Table addresses come from the ELF's own symbol table (cAnimalDetectionPostprocess_* / cVehicle...).
Writes cdnn_tables.npz next to this script.  Usage: python -I extract_tables.py [MAIN.raw]
"""
import hashlib, os, struct, sys
import numpy as np

MAIN = sys.argv[1] if len(sys.argv) > 1 else \
    'MAIN.raw'
ELF_SIZE, VEH_ASSET = 5750024, 0x1DAD2D0
with open(MAIN, 'rb') as f:
    f.seek(VEH_ASSET - 8 - ELF_SIZE)
    e = f.read(ELF_SIZE)
assert e[:4] == b'\x7fELF'
sha = hashlib.sha256(e).hexdigest()
assert sha.startswith('c7787ced'), sha

shoff, = struct.unpack_from('<I', e, 0x20)
shentsize, shnum, shstrndx = struct.unpack_from('<HHH', e, 0x2e)
sh = [struct.unpack_from('<10I', e, shoff + i * shentsize) for i in range(shnum)]
def secname(s): return e[sh[shstrndx][4] + s[0]:e.index(b'\0', sh[shstrndx][4] + s[0])].decode()
sec = {secname(s): s for s in sh}
symtab, strtab = sec['.symtab'], sec['.strtab']
syms = {}
for i in range(symtab[5] // 16):
    n, v, size, info, oth, shn = struct.unpack_from('<IIIBBH', e, symtab[4] + 16 * i)
    nm = e[strtab[4] + n:e.index(b'\0', strtab[4] + n)].decode('latin1')
    if 'DetectionPostprocess' in nm:
        syms[nm] = (v, size)
data = sec['.data.external']
def rd(name):
    v, size = syms[name]
    off = v - data[3] + data[4]
    return e[off:off + size], v

out = {'elf_sha256': sha}
for det, D in (('animal', 'Animal'), ('vehicle', 'Vehicle')):
    p = 'c%sDetectionPostprocess_' % D
    om = [k for k in syms if k.endswith('c%sDetectionPostprocess_OutmapSet_Table' % D)][0]
    raw, a = rd(om);                         out[det + '_outmap'] = np.frombuffer(raw, '<u2').reshape(-1, 3)   # W, H, nAnchor
    raw, a = rd(p + 'AnchorBox_Table');      out[det + '_anchors'] = np.frombuffer(raw, '<u2').reshape(-1, 2)  # w, h in 384x256 px
    raw, a = rd(p + 'AnchorNo_Table');       out[det + '_anchor_no'] = np.frombuffer(raw, 'u1')
    raw, a = rd(p + 'ClassEffectiveTh_Table'); out[det + '_eff_th'] = np.frombuffer(raw, '<u2')
    raw, a = rd(p + 'ClassReferenceTh_Table'); out[det + '_ref_th'] = np.frombuffer(raw, '<u2')
    raw, a = rd(p + 'Threshold_Table');      out[det + '_thresholds'] = np.frombuffer(raw, '<f4')
    raw, a = rd(p + 'CvIndex_Table');        idx = np.frombuffer(raw, 'u1').reshape(-1, 2)                     # (map<<4|anchor, class)
    out[det + '_cv_index'] = idx
    raw, a = rd(p + 'Cv_Table');             out[det + '_cv'] = np.frombuffer(raw, '<f4').reshape(len(idx), 1000)
    for k in ('outmap', 'anchors', 'anchor_no', 'eff_th', 'ref_th', 'thresholds', 'cv_index'):
        print(det, k, out[det + '_' + k].tolist())
    cv = out[det + '_cv']
    print(det, 'cv', cv.shape, 'monotone non-decreasing:', bool((np.diff(cv, axis=1) >= 0).all()),
          'first', cv[:, 0].round(5).tolist(), 'last', cv[:, -1].round(4).tolist())
    print(det, 'index where cv>=0.5:', [int(np.searchsorted(c, 0.5)) for c in cv])
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cdnn_tables.npz'), **out)
