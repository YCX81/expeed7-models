# SPDX-FileCopyrightText: 2026 RdWing
# SPDX-License-Identifier: AGPL-3.0-only
"""Pick training photos (COCO train2017, disjoint from the val2017 test photos)."""
import sys, json, numpy as np
import bench
ann = json.load(open(sys.argv[1])); out = sys.argv[2]
cats = {c['name']: c['id'] for c in ann['categories']}
by = {}
for a in ann['annotations']:
    by.setdefault(a['image_id'], set()).add(a['category_id'])
rng = np.random.default_rng(1)
ids = sorted(i['id'] for i in ann['images'])
pick = set()
for job, J in bench.JOBS.items():
    P = {cats[n] for n in J['pos']}
    pos = [i for i in ids if by.get(i, set()) & P]
    rng.shuffle(pos)
    pick |= set(pos[:1500])
    print(job, len(pos), 'positives available')
rest = [i for i in ids if i not in pick]; rng.shuffle(rest); pick |= set(rest[:1500])
names = {i['id']: i['file_name'] for i in ann['images']}
open(out, 'w').write(''.join(names[i] + '\n' for i in sorted(pick)))
print(len(pick), 'photos')
