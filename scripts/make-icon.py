#!/usr/bin/env python3
"""Generate the Curfew app icon from the same geometry as the in-app crescent mark.

The in-app rail logo (`paint_logo` in packages/curfew.app/widgets.blood) is drawn on a
26x26 canvas: accent circle (12, 13.5, r10.5), bg2 cutout circle (15.5, 11, r9.0),
ink star dot (18.5, 6, r1.7). This script rasterises exactly that mark (night palette
bg2 = 15,19,26; accent = 106,169,255; ink = 233,238,245) on a rounded-square tile so the
Dock/Finder icon matches what the app shows in its own rail.

Usage:
  python3 scripts/make-icon.py [iconset_dir] [out.icns]
  python3 scripts/make-icon.py build/Curfew.iconset scripts/Curfew.icns
"""
import os
import struct
import subprocess
import sys
import zlib

BG = (15, 19, 26)          # night bg2 (rail behind the in-app mark)
ACCENT = (106, 169, 255)   # night accent
INK = (233, 238, 245)      # night ink (star)

# In-app paint_logo geometry (26x26 canvas).
CANVAS = 26.0
C_ACCENT = (12.0, 13.5, 10.5)
C_CUT = (15.5, 11.0, 9.0)
C_STAR = (18.5, 6.0, 1.7)


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)


def write_png(path, w, h, pixels):
    rows = []
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            row.extend(pixels[y * w + x])
        rows.append(bytes(row))
    raw = b''.join(rows)
    data = b'\x89PNG\r\n\x1a\n'
    data += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
    data += chunk(b'IDAT', zlib.compress(raw, 9))
    data += chunk(b'IEND', b'')
    open(path, 'wb').write(data)


def rounded_inside(px, py, n, r):
    cx = min(max(px, r), n - r)
    cy = min(max(py, r), n - r)
    dx = px - cx
    dy = py - cy
    return dx * dx + dy * dy <= r * r + 0.5


def in_circle(x, y, c):
    dx = x - c[0]
    dy = y - c[1]
    return dx * dx + dy * dy <= c[2] * c[2]


def logo_color(x, y):
    """Color of the in-app mark at canvas coordinate (x, y), or None if empty.

    Draw order matches paint_logo: accent circle, bg2 cutout, ink star. The star
    circle is painted last and even where it pokes outside the accent circle (its
    top-right edge) — clipping it by the accent radius would cut the dot in half.
    """
    col = None
    if in_circle(x, y, C_ACCENT):
        col = ACCENT
    if in_circle(x, y, C_CUT):
        col = BG
    if in_circle(x, y, C_STAR):
        col = INK
    return col


def make(path, n):
    # Supersample for clean anti-aliased edges (4x up to 128 px, 2x above).
    ss = 4 if n <= 128 else 2
    m = n * ss
    r = n * 0.225
    hi = []
    scale = CANVAS / m
    for yy in range(m):
        cy = (yy + 0.5) * scale
        for xx in range(m):
            cx = (xx + 0.5) * scale
            if not rounded_inside((xx + 0.5) / ss, (yy + 0.5) / ss, n, r):
                hi.append((0, 0, 0, 0))
                continue
            col = logo_color(cx, cy)
            if col is None:
                col = BG
            hi.append((col[0], col[1], col[2], 255))
    pixels = []
    for y in range(n):
        for x in range(n):
            sr = sg = sb = sa = 0
            for dy in range(ss):
                row = (y * ss + dy) * m + x * ss
                for dx in range(ss):
                    p = hi[row + dx]
                    # premultiplied accumulation of straight-alpha samples
                    a = p[3]
                    sr += p[0] * a
                    sg += p[1] * a
                    sb += p[2] * a
                    sa += a
            k = ss * ss
            if sa == 0:
                pixels.append((0, 0, 0, 0))
            else:
                pixels.append((sr // sa, sg // sa, sb // sa, sa // k))
    write_png(path, n, n, pixels)


if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else 'Curfew.iconset'
    icns = sys.argv[2] if len(sys.argv) > 2 else (outdir[:-9] + '.icns' if outdir.endswith('.iconset') else None)
    os.makedirs(outdir, exist_ok=True)
    sizes = [16, 32, 32, 64, 128, 256, 256, 512, 512, 1024]
    names = [
        'icon_16x16.png', 'icon_16x16@2x.png', 'icon_32x32.png', 'icon_32x32@2x.png',
        'icon_128x128.png', 'icon_128x128@2x.png', 'icon_256x256.png', 'icon_256x256@2x.png',
        'icon_512x512.png', 'icon_512x512@2x.png',
    ]
    for name, n in zip(names, sizes):
        make(os.path.join(outdir, name), n)
    print('wrote', len(names), 'icon files to', outdir)
    if icns:
        subprocess.run(['/usr/bin/iconutil', '-c', 'icns', outdir, '-o', icns], check=True)
        print('wrote', icns)
