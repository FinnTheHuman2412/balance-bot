"""Summarise a kicad-cli DRC json: violation counts, every non-cosmetic violation, unconnected count per net."""
import collections, json, sys
d = json.load(open(sys.argv[1]))
COSMETIC = {'silk_overlap', 'silk_over_copper', 'silk_edge_clearance', 'via_dangling', 'track_dangling'}
print(collections.Counter(v['type'] for v in d['violations']))
for v in d['violations']:
    if v['type'] not in COSMETIC:
        print(v['type'], ' | '.join(i['description'][:80] + ' @' + str((round(i['pos']['x'] - 100, 2), round(i['pos']['y'] - 100, 2))) for i in v['items']))
u = collections.Counter()
for v in d['unconnected_items']:
    s = v['items'][0]['description']
    u[s.split('[')[1].split(']')[0] if '[' in s else '?'] += 1
print('unconnected', len(d['unconnected_items']))
print(u.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 30))
