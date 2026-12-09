"""crayon: turns a photo into a hand-drawn wax-crayon picture.

Usage:
  crayon INPUT OUT_DIR --mode portrait|scene [--name NAME] [--seed N] [--sparse 0-8|all] [--rect x0,y0,x1,y1]

Writes NAME.png: the crayon only, on a transparent background (never paper, never the photo).
--preview also writes NAME-preview.png on paper, for looking at it. Prints QA.
Hard rules (checked at the end, non-zero exit if broken):
  1. never cut off: nothing painted within the outer margin of the output
  2. never too sparse at the edge: the fade band keeps most of the interior's coverage
  3. never a background: every pixel outside the drawing is fully transparent
"""
import argparse, os, sys, numpy as np, cv2


def main(argv=None):

    ap = argparse.ArgumentParser(prog='crayon', description='Photo in, hand-drawn wax crayon out, on transparency.')
    ap.add_argument('input'); ap.add_argument('out', help='output folder (never the input folder)')
    ap.add_argument('--mode', choices=['portrait', 'scene'], required=True)
    ap.add_argument('--name'); ap.add_argument('--seed', type=int, default=100)
    ap.add_argument('--rect', help='portrait subject box as fractions x0,y0,x1,y1', default='0.15,0.1,0.92,1.0')
    ap.add_argument('--size', type=int, default=1000, help='output long edge')
    ap.add_argument('--sparse', default=None, help='level 0 (full) to 4 (sparse), 5-8 sparser still (detail thins too), decimals ok (1.5). "all" renders levels 1-4 side by side to compare. default: postcards 1, portraits 0')
    ap.add_argument('--length', type=float, default=1.0, help='stroke length multiplier, 1 is the approved look; 2-4 for long, loose lines')
    ap.add_argument('--width', type=float, default=1.0, help='stroke width multiplier, 1 is the approved look; 2-4 for broad crayon (draws fewer strokes, so coverage stays about the same)')
    ap.add_argument('--preview', action='store_true', help='also write NAME-preview.png on paper')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.sparse == 'all':   # render every level so you can see which works best
        import subprocess
        base = [sys.executable, '-m', 'crayon', a.input, a.out, '--mode', a.mode, '--seed', str(a.seed), '--rect', a.rect, '--size', str(a.size), '--length', str(a.length), '--width', str(a.width)] + (['--preview'] if a.preview else [])
        nm = a.name or a.input.rsplit('/', 1)[-1].rsplit('.', 1)[0] + '-crayon'
        procs = [subprocess.Popen(base + ['--name', f'{nm}-sparse{lv}', '--sparse', str(lv)]) for lv in (1, 2, 3, 4)]
        return max(p.wait() for p in procs)
    SPARSE_DEFAULT = {'portrait': 0, 'scene': 1}   # postcards: level 1 ; portraits keep the approved look
    level = float(a.sparse) if a.sparse is not None else SPARSE_DEFAULT[a.mode]
    if not 0 <= level <= 8: sys.exit('--sparse must be 0 to 8, or all')
    a.sparse = level / 4
    name = a.name or a.input.rsplit('/', 1)[-1].rsplit('.', 1)[0] + '-crayon'
    rng = np.random.default_rng(a.seed)

    # ---- the locked recipe -------------------------------------------------------
    WORK = {'portrait': 1200, 'scene': 1700}   # strokes are sized for this long edge; scenes need more strokes per landmark
    SAT = {'portrait': 1.45, 'scene': 1.2}
    VAL = (1.12, 16)
    PALETTE = 12           # a box of crayons, not every colour in the photo
    FLOW = 0.7             # 1 = strokes follow the form exactly, 0 = snap to horizontal/vertical dashes
    PASSES = [             # (length, width, grid step, opacity, where)
        (70, 20, 30, .90, 'body'),
        (52, 15, 22, .92, 'body'),
        (24,  9, 12, .95, 'detail'),
        (16,  6,  8, .95, 'fine'),     # scenes only: windows, spires, cables
    ]
    DETAIL = {'portrait': 0.22, 'scene': 0.14}
    EDGE_SIDE, EDGE_BOTTOM = 0.09, 0.14   # fade band, as a fraction of the picture: short, so the edge stays dense
    EDGE_EXP = 0.3                         # how quickly coverage drops inside that band (lower = denser)
    EDGE_NOISE = 0.12                      # ragged, hand-made edge
    MARGIN = 0.12                          # paper all round the drawing (rule 1)
    PAPER = np.array((240, 245, 248), np.float32)  # BGR warm paper
    # ------------------------------------------------------------------------------

    src = cv2.imread(a.input, cv2.IMREAD_UNCHANGED)
    if src is None: sys.exit(f'cannot read {a.input}')
    if src.dtype != np.uint8: src = (src / 257).astype(np.uint8)
    if src.ndim == 2: src = cv2.cvtColor(src, cv2.COLOR_GRAY2BGR)
    alpha = src[..., 3] if src.shape[2] == 4 else None   # a transparent PNG: only its opaque shape is drawn
    src = src[..., :3]
    ih, iw = src.shape[:2]
    k = WORK[a.mode] / max(ih, iw)
    img0 = cv2.resize(src, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    ph, pw = img0.shape[:2]

    shaped = alpha is not None and alpha.min() < 128
    if shaped:   # the input already says what to draw: use its shape, skip the cutout
        m0 = (cv2.resize(alpha, (pw, ph), interpolation=cv2.INTER_AREA) / 255.0).astype(np.float32)
        m0 = cv2.GaussianBlur(m0, (0, 0), 3*pw/800)
    elif a.mode == 'portrait':
        x0, y0, x1, y1 = [float(v) for v in a.rect.split(',')]
        mask = np.zeros((ph, pw), np.uint8)
        bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(img0, mask, (int(x0*pw), int(y0*ph), int((x1-x0)*pw), int((y1-y0)*ph)), bg, fg, 8, cv2.GC_INIT_WITH_RECT)
        m0 = np.where((mask == 1) | (mask == 3), 1, 0).astype(np.uint8)
        m0 = cv2.morphologyEx(m0, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m0)          # keep the person, drop stray background bits
        m0 = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.float32)
        m0 = cv2.GaussianBlur(m0, (0, 0), 3*pw/800)   # soft, not eroded: keeps hair and shoulders whole (approved portrait)
    else:
        m0 = np.ones((ph, pw), np.float32)

    # pad with paper so the drawing can never touch the output edge
    pad = int(MARGIN * max(ph, pw))
    img = cv2.copyMakeBorder(img0, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    m = cv2.copyMakeBorder(m0, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    # presence P: 1 inside, falling to 0 in a short ragged band where the photo ends
    low = cv2.GaussianBlur(rng.random((h//24+1, w//24+1)).astype(np.float32), (0, 0), 1.2)
    low = cv2.resize((low-low.mean())/low.std(), (w, h), interpolation=cv2.INTER_CUBIC)
    side = np.minimum(xx-pad, pad+pw-xx) / (EDGE_SIDE*pw)
    top = (yy-pad) / (EDGE_SIDE*ph)
    bottom = (pad+ph-yy) / (EDGE_BOTTOM*ph)
    P = np.clip(np.minimum.reduce([side, top if a.mode == 'scene' else np.ones_like(top)*9, bottom]) + low*EDGE_NOISE, 0, 1)
    if shaped: P = np.clip(1 + low*EDGE_NOISE, 0, 1)   # its own outline is the edge: dense right up to it, no rectangle fade
    P = P * (m > 0.5)

    # colour reference: smoothed, a bit more saturated, reduced to a crayon box
    ref = img.copy()
    for _ in range(4): ref = cv2.bilateralFilter(ref, 9, 40, 9)
    hsv = cv2.cvtColor(ref, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1]*SAT[a.mode]+12, 0, 255); hsv[..., 2] = np.clip(hsv[..., 2]*VAL[0]+VAL[1], 0, 255)
    ref = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    Z = ref.reshape(-1, 3)[((m > 0.5) if a.mode == 'portrait' else (P > 0.3)).reshape(-1)][::5].astype(np.float32)
    _, _, pal = cv2.kmeans(Z, PALETTE, None, (3, 20, 1), 3, cv2.KMEANS_PP_CENTERS)
    pick = lambda c: pal[((pal-c)**2).sum(1).argmin()]

    g = cv2.cvtColor(ref.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb = cv2.GaussianBlur(g, (0, 0), 10)
    gx = cv2.Sobel(gb, cv2.CV_32F, 1, 0, ksize=5); gy = cv2.Sobel(gb, cv2.CV_32F, 0, 1, ksize=5)
    det = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (0, 0), 3), cv2.CV_32F)), (0, 0), 8)
    det = det / (det[m > 0.5].max() if a.mode == 'portrait' else np.percentile(det[P > 0.5], 99.5))   # portrait: few detail strokes, reads human

    # wax: mottled coverage inside each stroke (crayon tooth), never hard holes
    n1 = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 3.0)
    n2 = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 0.9)
    wax = np.clip(0.78 + (n1-n1.mean())/n1.std()*0.10 + (n2-n2.mean())/n2.std()*0.14, 0.35, 1)
    canvas = np.ones((h, w, 3), np.float32) * PAPER
    ink = np.zeros((h, w), np.float32)   # coverage map, for QA
    cov = np.zeros((h, w), np.float32)   # real wax opacity: white crayon is still crayon, so alpha comes from this, not from colour

    def stroke(cx, cy, ang, L, W, col, alpha):
        r = int(L/2+W+6)
        x0, y0 = max(0, int(cx)-r), max(0, int(cy)-r); x1, y1 = min(w, int(cx)+r), min(h, int(cy)+r)
        if x1 <= x0 or y1 <= y0: return
        patch = np.zeros((y1-y0, x1-x0), np.float32)
        t = np.linspace(-L/2, L/2, 5); u = t/(L/2); bend = rng.normal(0, W*0.3)
        xs = cx+np.cos(ang)*t-np.sin(ang)*bend*(1-u**2); ys = cy+np.sin(ang)*t+np.cos(ang)*bend*(1-u**2)
        cv2.polylines(patch, [np.stack([xs-x0, ys-y0], 1).astype(np.int32)], False, 1.0, int(W), cv2.LINE_AA)
        patch = cv2.GaussianBlur(patch, (0, 0), 0.8)
        al = patch*wax[y0:y1, x0:x1]*alpha
        canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1]*(1-al[..., None]) + col*al[..., None]
        cov[y0:y1, x0:x1] = cov[y0:y1, x0:x1]*(1-al) + al
        np.maximum(ink[y0:y1, x0:x1], patch, out=ink[y0:y1, x0:x1])

    def direction(x, y):
        mag = abs(gx[y, x]) + abs(gy[y, x])
        flat = np.pi/2 if a.mode == 'portrait' else 0.0     # faces: upright strokes; skies/water: horizontal dashes
        ang = np.arctan2(gy[y, x], gx[y, x]) + np.pi/2 if mag > 1.5 else flat
        snap = np.round(ang/(np.pi/2))*(np.pi/2)
        return ang*FLOW + snap*(1-FLOW) + rng.normal(0, 0.12)

    s1, ex = min(a.sparse, 1), max(0, a.sparse-1)   # levels 0-4 unchanged; 5-8 (ex > 0) also thin detail, for abstract sources
    KEEP = {0: (1-0.75*s1)*(1-ex), 1: (1-0.6*s1)*(1-0.75*ex), 2: (1-0.2*s1)*(1-0.85*ex), 3: (1-0.2*s1)*(1-0.85*ex)}   # block-in thins most, detail stays
    THIN = 1-0.3*s1
    for pi, (L, W, step, alpha, where) in enumerate(PASSES):
        pts = [(x, y) for y in range(0, h, step) for x in range(0, w, step)]
        rng.shuffle(pts)
        for x, y in pts:
            x = int(np.clip(x+rng.uniform(-step/2, step/2), 0, w-1)); y = int(np.clip(y+rng.uniform(-step/2, step/2), 0, h-1))
            p = P[y, x]
            if p <= 0: continue
            if where == 'detail' and det[y, x] < DETAIL[a.mode]: continue
            if where == 'fine' and (a.mode != 'scene' or det[y, x] < 0.3): continue
            if rng.random() > p**EDGE_EXP: continue
            if a.sparse > 0 and rng.random() > KEEP[pi]: continue   # level 0 draws exactly the original
            if a.width > 1 and rng.random() > 1/a.width: continue   # wider strokes, fewer of them: coverage stays about the same
            stroke(x, y, direction(x, y), L*a.length*rng.uniform(0.75, 1.2)*(0.85+0.15*p), W*a.width*THIN*rng.uniform(0.85, 1.1),
                   pick(ref[y, x]+rng.normal(0, 8, 3)), alpha*(0.9+0.1*p))

    res = np.clip(canvas + cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.0)[..., None]*4*cov[..., None], 0, 255)   # tooth only in the wax

    # crop to the drawing with an even paper margin (never through it)
    ys, xs = np.nonzero(ink > 0.15)
    by0, by1, bx0, bx1 = ys.min(), ys.max(), xs.min(), xs.max()
    mg = int(0.06*max(by1-by0, bx1-bx0))
    if a.mode == 'portrait':   # square avatar
        s = max(by1-by0, bx1-bx0)+2*mg; cx, cy = (bx0+bx1)//2, (by0+by1)//2
        X0, Y0, X1, Y1 = cx-s//2, cy-s//2, cx-s//2+s, cy-s//2+s
    else:
        X0, Y0, X1, Y1 = bx0-mg, by0-mg, bx1+mg, by1+mg
    padc = max(0, -X0, -Y0, X1-w, Y1-h)
    res = cv2.copyMakeBorder(res, padc, padc, padc, padc, cv2.BORDER_CONSTANT, value=PAPER.tolist())
    ink = cv2.copyMakeBorder(ink, padc, padc, padc, padc, cv2.BORDER_CONSTANT, value=0)
    P = cv2.copyMakeBorder(P, padc, padc, padc, padc, cv2.BORDER_CONSTANT, value=0)
    cov = cv2.copyMakeBorder(cov, padc, padc, padc, padc, cv2.BORDER_CONSTANT, value=0)
    sl = (slice(Y0+padc, Y1+padc), slice(X0+padc, X1+padc))
    res, ink, P, cov = res[sl], ink[sl], P[sl], cov[sl]
    kk = a.size / max(res.shape[:2])
    out = cv2.resize(res, None, fx=kk, fy=kk, interpolation=cv2.INTER_AREA)
    if a.preview: cv2.imwrite(f'{a.out}/{name}-preview.png', out.astype(np.uint8))
    al = np.clip(cv2.resize(cov, (out.shape[1], out.shape[0]), interpolation=cv2.INTER_AREA), 0, 1)
    al[al < 0.03] = 0
    col = np.clip(np.where(al[..., None] > 0, (out-PAPER*(1-al[..., None]))/np.maximum(al[..., None], 0.03), 0), 0, 255)
    cv2.imwrite(f'{a.out}/{name}.png', np.dstack([col, al*255]).astype(np.uint8))

    # ---- QA: the two hard rules -----------------------------------------------------
    ink_o = cv2.resize(ink, (out.shape[1], out.shape[0]), interpolation=cv2.INTER_AREA)
    P_o = cv2.resize(P, (out.shape[1], out.shape[0]), interpolation=cv2.INTER_AREA)
    b = max(2, int(0.03*max(out.shape[:2])))
    border = np.concatenate([ink_o[:b].ravel(), ink_o[-b:].ravel(), ink_o[:, :b].ravel(), ink_o[:, -b:].ravel()])
    cut = (border > 0.15).mean()
    core = ink_o[P_o > 0.95]; band = ink_o[(P_o > 0.35) & (P_o < 0.8)]
    cov_core = (core > 0.15).mean(); cov_band = (band > 0.15).mean() if band.size else 1
    ratio = cov_band / max(cov_core, 1e-6)
    abord = np.concatenate([al[:b].ravel(), al[-b:].ravel(), al[:, :b].ravel(), al[:, -b:].ravel()])
    bgpx = al[ink_o < 1e-4]   # untouched by any stroke
    nobg = abord.max() == 0 and (bgpx.max() if bgpx.size else 0) == 0
    ok_cut, ok_sparse = cut < 0.002, ratio > 0.6
    print(f'{name}: cut-off {cut:.4f} ({"ok" if ok_cut else "FAIL"}), edge density {ratio:.2f} of interior ({"ok" if ok_sparse else "FAIL"}), background {"none (ok)" if nobg else "FAIL"}')
    return 0 if ok_cut and ok_sparse and nobg else 1


if __name__ == '__main__':
    sys.exit(main())
