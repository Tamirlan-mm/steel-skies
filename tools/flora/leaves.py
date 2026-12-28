"""Cut single leaves out of the CC0 scans: every leaf becomes a square RGBA
picture, stem down, tip up, plus its normal map and its real length.

  python leaves.py <src folder> <out folder>
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as nd

SRC, OUT = sys.argv[1], sys.argv[2]
SIZE = 512
os.makedirs(OUT, exist_ok=True)


def load(p, mode='RGB'):
    return np.asarray(ImageOps.exif_transpose(Image.open(p)).convert(mode), np.float32) / 255


def fill(rgb, a):
    """Colour under the transparent part: the nearest opaque texel, so no halo."""
    i = nd.distance_transform_edt(a < 0.6, return_distances=False, return_indices=True)
    return rgb[i[0], i[1]]


def cut(name, rgb, alpha, nrm, turn, length, keep=None, min_area=0.002):
    """turn: degrees the picture is turned so the tip points up."""
    lab, n = nd.label(alpha > 0.5)
    area = nd.sum(alpha > 0.5, lab, range(1, n + 1))
    out = []
    order = [i for i in np.argsort(-area) if area[i] > min_area * alpha.size]
    boxes = nd.find_objects(lab)
    order.sort(key=lambda i: (round(boxes[i][0].start / alpha.shape[0] * 6), boxes[i][1].start))
    for k, i in enumerate(order):
        if keep is not None and k not in keep:
            continue
        sl = boxes[i]
        m = nd.binary_dilation(lab[sl] == i + 1, iterations=2)
        a = alpha[sl] * m
        h, w = a.shape
        s = int(max(h, w) * 1.5)
        def pad(x):
            o = np.zeros((s, s) + x.shape[2:], np.float32)
            y0, x0 = (s - h) // 2, (s - w) // 2
            o[y0:y0 + h, x0:x0 + w] = x
            return o
        A = pad(a)
        C = pad(fill(rgb[sl], a) * 1.0)
        N = pad(nrm[sl] * 2 - 1) if nrm is not None else None
        t = turn[k] if isinstance(turn, (list, tuple)) else turn
        if t:
            r = lambda x: nd.rotate(x, t, reshape=False, order=1, axes=(1, 0))
            A, C = r(A), r(C)
            if N is not None:
                N = r(N)
                c, q = np.cos(np.radians(t)), np.sin(np.radians(t))
                # turning the picture turns the slopes with it
                N = np.dstack([N[..., 0] * c - N[..., 1] * q, N[..., 0] * q + N[..., 1] * c, N[..., 2]])
        ys, xs = np.where(A > 0.5)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        # the stem's foot: mean x of the lowest rows is the axis
        hh = y1 - y0
        foot = xs[ys > y1 - max(3, hh * 0.03)].mean()
        s2 = int(max(hh, 2 * max(foot - x0, x1 - foot)) * 1.04)
        cx, top = int(foot), y1 - s2 + int(s2 * 0.01)
        def crop(x, fillv=0.0):
            o = np.full((s2, s2) + x.shape[2:], fillv, np.float32)
            for yy in range(s2):
                sy = top + yy
                if 0 <= sy < x.shape[0]:
                    a0, b0 = max(0, cx - s2 // 2), min(x.shape[1], cx - s2 // 2 + s2)
                    o[yy, a0 - (cx - s2 // 2):b0 - (cx - s2 // 2)] = x[sy, a0:b0]
            return o
        A2, C2 = crop(A), crop(C)
        C2 = fill(C2, A2)
        im = Image.fromarray((np.dstack([C2, A2]).clip(0, 1) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)
        f = f'{name}_{len(out)}'
        im.save(f'{OUT}/{f}.png')
        if N is not None:
            N2 = crop(N); N2[A2 < 0.5] = (0, 0, 1)
            N2 /= np.linalg.norm(N2, axis=2, keepdims=True).clip(1e-4)
            Image.fromarray(((N2 * 0.5 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS).save(f'{OUT}/{f}_n.png')
        op = A2 > 0.5
        out.append({'f': f, 'aspect': float((x1 - x0) / hh), 'rgb': [float(v) for v in C2[op].mean(0)], 'n': N is not None})
    print(name, len(out), [round(o['aspect'], 2) for o in out])
    return {'length': length, 'leaves': out}


def acg(i, turn, length, keep=None):
    p = f'{SRC}/acg/{i}/{i}_2K-JPG_'
    return cut(i, load(p + 'Color.jpg'), load(p + 'Opacity.jpg', 'L'), load(p + 'NormalGL.jpg'), turn, length, keep)


def photo(f, box, mask, turn, length, name):
    rgb = load(f'{SRC}/inat/{f}.jpg')
    h, w = rgb.shape[:2]
    rgb = rgb[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)]
    m = mask(rgb)
    m = nd.binary_opening(m, iterations=2)
    m = nd.binary_fill_holes(nd.binary_closing(m, iterations=6))
    lab, n = nd.label(m)
    ar = nd.sum(m, lab, range(1, n + 1))
    m = np.isin(lab, [i + 1 for i in range(n) if ar[i] > 0.25 * ar.max()])
    a = nd.gaussian_filter(m.astype(np.float32), 1.2)
    # a shallow relief from the veins: a photo carries no normals
    lum = nd.gaussian_filter(rgb.mean(2), 1.5)
    hp = lum - nd.gaussian_filter(lum, 14)
    gy, gx = np.gradient(hp)
    nrm = np.dstack([-gx * 9, gy * 9, np.ones_like(gx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    return cut(name, rgb, a, nrm * 0.5 + 0.5, turn, length)


def main():
    lib = {
        'oak': acg('LeafSet016', 0, 0.11),
        'beech': acg('LeafSet024', 0, 0.085),
        'hornbeam': acg('LeafSet014', 0, 0.085),
        'hazel': acg('LeafSet009', 0, 0.095),
        'elm': acg('LeafSet001', 0, 0.075),
        'sprig': acg('LeafSet002', 0, 0.075),
        'slim': acg('LeafSet013', 0, 0.06),
    }
    g = lambda c: (c[..., 1] > c[..., 0] * 1.04) & (c[..., 1] > c[..., 2] * 1.12) & (c[..., 1] > 0.17)
    lib['birch'] = photo('birch_501693901', (0.02, 0.1, 0.98, 0.66), g, 0, 0.055, 'birch')
    lib['poplar'] = photo('poplar_144594789', (0, 0, 1, 1), lambda c: (c.mean(2) < 0.43) & (c[..., 0] < c[..., 1] * 1.12) | (c[..., 1] > c[..., 0] * 1.03) & (c[..., 1] > c[..., 2] * 1.5), 0, 0.075, 'poplar')
    json.dump(lib, open(f'{OUT}/leaves.json', 'w'), indent=1)


main()
