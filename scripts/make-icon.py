#!/usr/bin/env python3
import os, struct, sys, zlib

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

BG = (11, 14, 19)
ACCENT = (106, 169, 255)
AMBER = (242, 184, 92)
SAGE = (95, 211, 160)
RUST = (255, 123, 138)
SLATE = (143, 163, 184)
PANEL = (18, 24, 33)

def rounded_inside(px, py, w, h, r):
    cx = min(max(px, r), w - 1 - r)
    cy = min(max(py, r), h - 1 - r)
    dx = px - cx
    dy = py - cy
    return dx * dx + dy * dy <= r * r + 0.5

def make(path, n):
    r = n * 0.22
    pad = n * 0.16
    gap = max(1.0, n * 0.025)
    x0 = pad
    y0 = pad
    x1 = n - pad
    y1 = n - pad
    split = x0 + (x1 - x0) * 0.56
    rsplit = y0 + (y1 - y0) * 0.46
    midx = split + gap
    midy = rsplit + gap
    sx = midx + (x1 - midx) * 0.48
    pixels = []
    for y in range(n):
        for x in range(n):
            if not rounded_inside(x + 0.5, y + 0.5, n, n, r):
                pixels.append((0, 0, 0, 0))
                continue
            col = BG
            inside_pad = x0 <= x < x1 and y0 <= y < y1
            if inside_pad:
                if x < split and y < y1:
                    col = ACCENT
                elif x >= midx and y < rsplit:
                    col = AMBER
                elif x >= midx and y >= midy and x < sx:
                    col = SAGE
                elif x >= sx and y >= midy and x < x1:
                    col = SLATE
                elif x >= midx and y >= rsplit and y < midy:
                    col = BG
                else:
                    col = RUST if x >= sx and y < rsplit else PANEL
            pixels.append((col[0], col[1], col[2], 255))
    write_png(path, n, n, pixels)

if __name__ == '__main__':
    outdir = sys.argv[1]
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
