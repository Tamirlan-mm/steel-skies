import json, sys, numpy as np
d = sys.argv[1]; H, D, G = [json.load(open(f'{d}/{r}.json')) for r in ('host', 'driver', 'gunner')]
h = np.array(H['log'], float); T = h[:, 0]
def at(L):
    L = np.array(L, float); L = L[(L[:, 0] > T[0]) & (L[:, 0] < T[-1] - 1)]
    i = np.searchsorted(T, L[:, 0]) - 1; k = (L[:, 0] - T[i])[:, None]
    p = h[i, 1:4] * (1 - k) + h[i + 1, 1:4] * k
    y = np.unwrap(h[:, 8]); ty = y[i] * (1 - k[:, 0]) + y[i + 1] * k[:, 0]
    dy = (L[:, 8] - ty + np.pi) % (2 * np.pi) - np.pi
    return L, np.linalg.norm(L[:, 1:4] - p, axis=1), np.degrees(np.abs(dy))
for n, S in (('driver', D), ('gunner', G)):
    L, e, dy = at(S['log']); print(f'{n}: {len(L)} pictures, hull off the truth: mean {e.mean()*1000:.2f} mm, worst {e.max()*1000:.1f} mm; turret worst {dy.max():.3f} deg')
yaw = np.arctan2(2 * (h[:, 4] * h[:, 6] + h[:, 5] * h[:, 7]), 1 - 2 * (h[:, 4] ** 2 + h[:, 5] ** 2))
want = np.arctan2(300 - h[:, 1], 500 - h[:, 3]); err = np.degrees(np.abs((yaw + h[:, 8] - want + np.pi) % (2 * np.pi) - np.pi))[300:]
v = np.linalg.norm(np.diff(h[:, 1:4], axis=0), axis=1) * 60
print(f'tank: top {v.max():.1f} m/s, {v.sum()/60:.0f} m driven, hull turned {np.degrees(np.abs(np.diff(np.unwrap(yaw))).sum()):.0f} deg')
print(f'gun on the target while the other one drives: mean {err.mean():.3f} deg, worst {err.max():.3f} deg')
lag = np.array(G['seen'][:len(G['pressed'])]) - np.array(G['pressed'][:len(G['seen'])])
print('shots', len(H['shots']), 'pressed', len(G['pressed']), 'button to seeing the shot, ms:', (lag / 60 * 1000).round().tolist()); print("orders for another man's seat refused:", H['refused'])
