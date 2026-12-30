#!/usr/bin/env python3
"""OBJECT_001 // DIGITAL ROSE

A rose drawn entirely in ASCII characters. A small 3D model of the bloom,
stem, and leaves is shaded and then revealed character by character.

    python rose.py
    python rose.py --speed 2 --size 1.2
    python rose.py --no-color --no-anim
"""

from __future__ import annotations

import argparse
import math
import os
import random
import shutil
import sys
import time

# Short density ramp: dark petals stay quiet, lit rims read as solid.
RAMP = " .:-=+*#%@"

TITLE = "OBJECT_001 // DIGITAL ROSE"

# Terminal cells are taller than they are wide.
CELL_ASPECT = 0.50


def clamp(value, lo=0.0, hi=1.0):
    if value < lo:
        return lo
    if value > hi:
        return hi
    return value


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(edge0, edge1, x):
    t = clamp((x - edge0) / (edge1 - edge0 if edge1 != edge0 else 1.0))
    return t * t * (3.0 - 2.0 * t)


def normalize(x, y, z):
    length = math.sqrt(x * x + y * y + z * z) or 1.0
    return x / length, y / length, z / length


def cross(ax, ay, az, bx, by, bz):
    return ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx


class Vert:
    __slots__ = ("x", "y", "z", "nx", "ny", "nz", "part", "birth", "tone", "pid")

    def __init__(self, x, y, z, part, birth, tone, pid=0):
        self.x = x
        self.y = y
        self.z = z
        self.nx = 0.0
        self.ny = 1.0
        self.nz = 0.0
        self.part = part
        self.birth = birth
        self.tone = tone
        self.pid = pid


def grid_normals(grid):
    rows = len(grid)
    cols = len(grid[0])
    normals = [[(0.0, 1.0, 0.0)] * cols for _ in range(rows)]
    for i in range(rows):
        for j in range(cols):
            i0 = 0 if i == 0 else i - 1
            i1 = rows - 1 if i + 1 == rows else i + 1
            j0 = 0 if j == 0 else j - 1
            j1 = cols - 1 if j + 1 == cols else j + 1
            a = grid[i1][j]
            b = grid[i0][j]
            c = grid[i][j1]
            d = grid[i][j0]
            ux, uy, uz = a.x - b.x, a.y - b.y, a.z - b.z
            vx, vy, vz = c.x - d.x, c.y - d.y, c.z - d.z
            normals[i][j] = normalize(*cross(ux, uy, uz, vx, vy, vz))
    return normals


def mesh_from_grid(grid, tris):
    normals = grid_normals(grid)
    rows = len(grid)
    cols = len(grid[0])
    for i in range(rows):
        for j in range(cols):
            nx, ny, nz = normals[i][j]
            grid[i][j].nx = nx
            grid[i][j].ny = ny
            grid[i][j].nz = nz
    for i in range(rows - 1):
        for j in range(cols - 1):
            a = grid[i][j]
            b = grid[i][j + 1]
            c = grid[i + 1][j]
            d = grid[i + 1][j + 1]
            tris.append((a, c, b))
            tris.append((b, c, d))


def petal_half_width(u):
    """Narrow claw at the base, wide middle, softly rounded tip."""
    body = math.sin(math.pi * (u ** 0.62)) ** 0.48
    tip = 1.0 - 0.28 * smooth(0.84, 1.0, u)
    base = 0.28 + 0.72 * smooth(0.0, 0.16, u)
    return body * tip * base


def add_petal(tris, azimuth, lean, length, width, cup, curl, base_r, y0, birth0, rng, pid):
    along_n = 20
    across_n = 13
    phase = rng.uniform(0.0, math.tau)
    grid = []
    cos_l, sin_l = math.cos(lean), math.sin(lean)
    cos_a, sin_a = math.cos(azimuth), math.sin(azimuth)

    for i in range(along_n):
        u = i / (along_n - 1)
        half = width * petal_half_width(u)
        # Outer petals curl at the lip so the silhouette breaks into lobes.
        lip = curl * smooth(0.42, 1.0, u)
        droop = 0.06 * max(0.0, lean - 0.45) * (u ** 2.0)
        row = []
        for j in range(across_n):
            s = (j / (across_n - 1)) * 2.0 - 1.0
            across = s * half
            # Deep cup so neighbouring petals leave a visible fold.
            lift = cup * (s * s) * math.sin(math.pi * (u ** 0.85))
            lift += 0.016 * math.sin(5.0 * s + phase) * (u ** 2) * abs(s)
            along = u * length * (1.0 - 0.06 * lip)
            local_y = along * cos_l - (lift * 0.25) * sin_l - droop + lip * 0.22
            local_out = base_r + along * sin_l + lift * cos_l + lip * 0.35
            # Twist tucks one edge under the next petal.
            twist = 0.10 * s * (0.35 + 0.65 * u)
            out = local_out * math.cos(twist) - across * math.sin(twist)
            side = local_out * math.sin(twist) + across * math.cos(twist)
            x = side * cos_a + out * sin_a
            z = -side * sin_a + out * cos_a
            y = y0 + local_y
            rim = smooth(0.62, 1.0, u) + 0.70 * smooth(0.48, 1.0, abs(s))
            # Centre of the cup stays darker than the rim.
            tone = clamp(0.16 + 0.28 * u + 0.48 * rim - 0.18 * (1.0 - abs(s)))
            birth = birth0 + 0.10 * u + 0.02 * abs(s)
            row.append(Vert(x, y, z, "petal", birth, tone, pid))
        grid.append(row)
    mesh_from_grid(grid, tris)


def add_stem(tris):
    height_n = 28
    around_n = 10
    grid = []
    y_bot, y_top = -1.52, 0.16
    for i in range(height_n):
        t = i / (height_n - 1)
        y = lerp(y_bot, y_top, t)
        bend = 0.035 * math.sin(2.0 * y)
        radius = 0.055 + 0.018 * smooth(0.75, 1.0, t)
        row = []
        for j in range(around_n):
            a = (j / around_n) * math.tau
            rr = radius * (1.0 + 0.05 * math.cos(3.0 * a))
            x = bend + rr * math.cos(a)
            z = rr * math.sin(a)
            birth = 0.02 + 0.26 * t
            tone = 0.30 + 0.25 * abs(math.cos(a))
            row.append(Vert(x, y, z, "stem", birth, tone, 1))
        # Close the tube by repeating the first column.
        row.append(row[0])
        grid.append(row)
    mesh_from_grid(grid, tris)


def add_leaf(tris, y0, heading, length, width, lift, birth0):
    along_n = 16
    across_n = 9
    grid = []
    cos_h, sin_h = math.cos(heading), math.sin(heading)
    for i in range(along_n):
        u = i / (along_n - 1)
        profile = math.sin(math.pi * (u ** 0.75)) ** 0.78
        serration = 1.0 + 0.12 * math.sin(u * 20.0) * smooth(0.10, 0.30, u)
        half = width * profile * serration
        # Pinch the tip to a point.
        if u > 0.86:
            half *= 1.0 - 0.65 * smooth(0.86, 1.0, u)
        row = []
        for j in range(across_n):
            s = (j / (across_n - 1)) * 2.0 - 1.0
            along = u * length
            side = s * half
            ridge = 0.028 * (1.0 - abs(s)) * profile
            arch = lift * math.sin(math.pi * u * 0.9) - 0.28 * (u ** 1.7)
            x = along * sin_h + side * cos_h
            z = along * cos_h - side * sin_h
            y = y0 + arch + ridge
            vein = smooth(0.22, 0.0, abs(s))
            edge = smooth(0.70, 1.0, abs(s))
            tone = clamp(0.24 + 0.40 * vein + 0.30 * edge + 0.10 * u)
            birth = birth0 + 0.14 * u + 0.025 * abs(s)
            row.append(Vert(x, y, z, "leaf", birth, tone, 2))
        grid.append(row)
    mesh_from_grid(grid, tris)


def add_sepal(tris, azimuth, birth0):
    along_n = 8
    across_n = 5
    grid = []
    cos_a, sin_a = math.cos(azimuth), math.sin(azimuth)
    for i in range(along_n):
        u = i / (along_n - 1)
        half = 0.05 * math.sin(math.pi * (0.12 + 0.88 * u)) ** 0.75
        row = []
        for j in range(across_n):
            s = (j / (across_n - 1)) * 2.0 - 1.0
            out = 0.04 + 0.30 * u
            y = 0.00 - 0.18 * (u ** 1.35)
            x = out * sin_a + s * half * cos_a
            z = out * cos_a - s * half * sin_a
            row.append(Vert(x, y, z, "leaf", birth0 + 0.06 * u, 0.36 + 0.2 * u, 3))
        grid.append(row)
    mesh_from_grid(grid, tris)


def add_heart(tris):
    """Tight inner spiral so the top of the bloom reads as a rose."""
    along_n = 22
    across_n = 6
    grid = []
    for i in range(along_n):
        t = i / (along_n - 1)
        angle = t * 4.8 * math.pi
        radius = 0.025 + 0.14 * t
        y = 0.70 - 0.22 * t
        row = []
        for j in range(across_n):
            s = (j / (across_n - 1)) * 2.0 - 1.0
            # A short upright ribbon winding into the centre.
            rr = radius + s * 0.018
            x = rr * math.sin(angle)
            z = rr * math.cos(angle)
            yy = y + 0.03 * (1.0 - abs(s))
            row.append(Vert(x, yy, z, "petal", 0.50 + 0.08 * t, 0.40 + 0.35 * t, 4))
        grid.append(row)
    mesh_from_grid(grid, tris)


def build_rose(seed=1):
    rng = random.Random(seed)
    tris = []
    add_stem(tris)
    add_leaf(tris, y0=-0.74, heading=-1.85, length=0.90, width=0.27, lift=0.28, birth0=0.30)
    add_leaf(tris, y0=-1.02, heading=1.72, length=0.96, width=0.28, lift=0.22, birth0=0.36)
    for k in range(5):
        add_sepal(tris, azimuth=k * math.tau / 5.0 + 0.4, birth0=0.46)
    add_heart(tris)

    # Inner petals stand up; outer petals open and keep a scalloped rim.
    # Widths stay narrow enough that neighbouring petals read as separate lobes.
    layers = (
        (5, 0.22, 0.40, 0.11, 0.07, 0.03, 0.01, 0.54, 0.10),
        (6, 0.40, 0.54, 0.13, 0.10, 0.05, 0.02, 0.62, 0.55),
        (6, 0.58, 0.68, 0.16, 0.13, 0.09, 0.035, 0.70, 0.20),
        (7, 0.76, 0.84, 0.18, 0.16, 0.14, 0.05, 0.78, 0.48),
        (7, 0.90, 0.96, 0.22, 0.18, 0.18, 0.06, 0.88, 0.05),
    )
    index = 0
    for count, lean, length, width, cup, curl, base_r, birth0, phase in layers:
        for n in range(count):
            add_petal(
                tris,
                azimuth=phase + n * math.tau / count + rng.uniform(-0.02, 0.02),
                lean=lean + rng.uniform(-0.02, 0.02),
                length=length * rng.uniform(0.97, 1.03),
                width=width * rng.uniform(0.96, 1.04),
                cup=cup,
                curl=curl,
                base_r=base_r,
                y0=0.04,
                birth0=birth0 + 0.008 * n,
                rng=rng,
                pid=10 + index,
            )
            index += 1
    return tris


# Key light from the upper left, matching the cover frame.
LIGHT = normalize(-0.42, 0.78, 0.62)


def shade(nx, ny, nz, tone):
    # Thin surfaces: light whichever face is toward the camera.
    if nz < 0.0:
        nx, ny, nz = -nx, -ny, -nz
    ndotl = clamp(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2])
    fill = clamp(0.40 + 0.30 * ny)
    lit = 0.34 + 0.52 * ndotl + 0.14 * fill
    return clamp(lit * (0.70 + 0.30 * tone))


def rotate_vert(v, yaw, pitch):
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x1 = v.x * cy + v.z * sy
    z1 = -v.x * sy + v.z * cy
    y2 = v.y * cp - z1 * sp
    z2 = v.y * sp + z1 * cp
    nx1 = v.nx * cy + v.nz * sy
    nz1 = -v.nx * sy + v.nz * cy
    ny2 = v.ny * cp - nz1 * sp
    nz2 = v.ny * sp + nz1 * cp
    return x1, y2, z2, nx1, ny2, nz2


def project_rose(tris, width, height, yaw=-0.22, pitch=0.82, size=1.0):
    usable_h = max(8, height - 1)
    span_x = 2.35
    span_y = 2.30
    scale = min((width - 2) / span_x, (usable_h - 1) / (span_y * CELL_ASPECT))
    scale *= size

    cx = (width - 1) * 0.50
    # Bloom sits in the upper half; stem and leaves fill the rest.
    cy = usable_h * 0.42

    depth = [[-1e9] * width for _ in range(height)]
    cells = [[None] * width for _ in range(height)]

    def project(v):
        x, y, z, nx, ny, nz = rotate_vert(v, yaw, pitch)
        persp = 1.0 / (1.0 + 0.07 * (z + 1.4))
        sx = cx + x * scale * persp
        sy = cy - y * scale * CELL_ASPECT * persp
        bright = shade(nx, ny, nz, v.tone)
        return sx, sy, z, bright, v.part, v.birth, v.pid

    for tri in tris:
        p0 = project(tri[0])
        p1 = project(tri[1])
        p2 = project(tri[2])
        raster_triangle(cells, depth, p0, p1, p2, width, usable_h)

    fill_cracks(cells, width, usable_h)
    carve_folds(cells, width, usable_h)

    order = []
    for y in range(height):
        for x in range(width):
            cell = cells[y][x]
            if cell is not None:
                order.append((cell[2], y, x))
    order.sort()
    return cells, order


def fill_cracks(cells, width, height):
    """Close one-cell gaps left between neighbouring petal samples."""
    snapshot = [row[:] for row in cells]
    for y in range(1, height - 1):
        for x in range(1, width - 1):
            if snapshot[y][x] is not None:
                continue
            votes = []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    cell = snapshot[y + dy][x + dx]
                    if cell is not None:
                        votes.append(cell)
            if len(votes) < 6:
                continue
            # Only fill when the surrounding cells belong to the bloom or a leaf.
            bright = sum(v[0] for v in votes) / len(votes)
            part = votes[0][1]
            birth = sum(v[2] for v in votes) / len(votes)
            pid = votes[0][3]
            cells[y][x] = (bright, part, birth, pid)


def carve_folds(cells, width, height):
    """Darken petal creases and lift the outer rim so petals stay distinct."""
    snapshot = [row[:] for row in cells]
    for y in range(height):
        for x in range(width):
            cell = snapshot[y][x]
            if cell is None:
                continue
            bright, part, birth, pid = cell
            empty = 0
            other = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    ny, nx = y + dy, x + dx
                    if ny < 0 or nx < 0 or ny >= height or nx >= width or snapshot[ny][nx] is None:
                        empty += 1
                        continue
                    if snapshot[ny][nx][3] != pid:
                        other += 1
            if part == "petal":
                if empty:
                    bright = clamp(bright + 0.18)
                elif other >= 3:
                    # Only the deeper overlap reads as a fold.
                    bright = clamp(bright - 0.10)
            elif empty:
                bright = clamp(bright + 0.10)
            # Covered cells stay bright enough to hold a visible glyph.
            bright = max(bright, 0.28 if part == "petal" else 0.32)
            cells[y][x] = (bright, part, birth, pid)


def raster_triangle(cells, depth, p0, p1, p2, width, height):
    x0, y0, z0, b0, part, t0, pid = p0
    x1, y1, z1, b1, _part, t1, _pid = p1
    x2, y2, z2, b2, _part2, t2, _pid2 = p2

    min_x = max(0, int(math.floor(min(x0, x1, x2))))
    max_x = min(width - 1, int(math.ceil(max(x0, x1, x2))))
    min_y = max(0, int(math.floor(min(y0, y1, y2))))
    max_y = min(height - 1, int(math.ceil(max(y0, y1, y2))))
    if min_x > max_x or min_y > max_y:
        return

    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(area) < 1e-8:
        return
    inv = 1.0 / area

    for y in range(min_y, max_y + 1):
        py = y + 0.5
        for x in range(min_x, max_x + 1):
            px = x + 0.5
            w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) * inv
            w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) * inv
            w2 = 1.0 - w0 - w1
            # Small bias so shared edges do not leave cracks.
            if w0 < -0.02 or w1 < -0.02 or w2 < -0.02:
                continue
            z = w0 * z0 + w1 * z1 + w2 * z2
            if z <= depth[y][x]:
                continue
            bright = w0 * b0 + w1 * b1 + w2 * b2
            birth = w0 * t0 + w1 * t1 + w2 * t2
            depth[y][x] = z
            cells[y][x] = (bright, part, birth, pid)


def glyph_for(brightness):
    index = int(clamp(brightness) * (len(RAMP) - 1) + 0.5)
    if index >= len(RAMP):
        index = len(RAMP) - 1
    # Covered cells never fall back to a blank space.
    if index < 2:
        index = 2
    return RAMP[index]


def petal_color(brightness):
    t = clamp(brightness)
    r = int(lerp(150, 255, t ** 0.70))
    g = int(lerp(18, 176, t ** 1.15))
    b = int(lerp(64, 214, t ** 0.80))
    return r, g, b


def leaf_color(brightness):
    t = clamp(brightness)
    r = int(lerp(8, 120, t))
    g = int(lerp(70, 220, t ** 0.75))
    b = int(lerp(36, 140, t))
    return r, g, b


def ansi_fg(rgb):
    return "\033[38;2;%d;%d;%dm" % rgb


def enable_terminal():
    """Enable ANSI escapes on Windows consoles and prefer UTF-8 output."""
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)
            mode = ctypes.c_uint()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def render_lines(cells, revealed, color, caption, flash=None):
    height = len(cells)
    width = len(cells[0])
    flash = flash or set()
    lines = []
    reset = "\033[0m" if color else ""
    for y in range(height - 1):
        parts = []
        last = None
        row = cells[y]
        for x in range(width):
            cell = row[x]
            if cell is None or (y, x) not in revealed:
                if last is not None:
                    parts.append(reset)
                    last = None
                parts.append(" ")
                continue
            brightness, part, _birth = cell[0], cell[1], cell[2]
            ch = glyph_for(brightness)
            lit = (y, x) in flash
            if lit:
                ch = "@"
            if color:
                if lit:
                    rgb = (255, 240, 248) if part == "petal" else (220, 255, 230)
                elif part == "petal":
                    rgb = petal_color(brightness)
                else:
                    rgb = leaf_color(brightness)
                code = ansi_fg(rgb)
                if code != last:
                    parts.append(code)
                    last = code
            parts.append(ch)
        if last is not None:
            parts.append(reset)
        lines.append("".join(parts))

    caption = caption[:width].ljust(width)
    if color:
        lines.append("\033[38;2;176;176;186m" + caption + reset)
    else:
        lines.append(caption)
    return lines


def paint(lines):
    sys.stdout.write("\033[H")
    sys.stdout.write("\n".join(lines))
    sys.stdout.flush()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Draw an ASCII rose and build it character by character."
    )
    parser.add_argument("--speed", type=float, default=1.0, help="animation speed multiplier (default: 1.0)")
    parser.add_argument("--size", type=float, default=1.0, help="rose scale inside the canvas (default: 1.0)")
    parser.add_argument("--width", type=int, default=0, help="canvas width in characters")
    parser.add_argument("--height", type=int, default=0, help="canvas height in characters")
    parser.add_argument("--no-color", action="store_true", help="plain ASCII, no ANSI colour")
    parser.add_argument("--no-anim", action="store_true", help="print the finished rose and exit")
    parser.add_argument(
        "--hold",
        type=float,
        default=None,
        help="seconds to keep the finished rose (default: wait for Enter)",
    )
    parser.add_argument("--seed", type=int, default=1, help="small shape variation (default: 1)")
    return parser.parse_args(argv)


def canvas_size(args):
    term = shutil.get_terminal_size(fallback=(80, 40))
    width = args.width if args.width > 0 else term.columns
    height = args.height if args.height > 0 else term.lines
    return max(40, width), max(18, height)


def stage_name(birth):
    if birth < 0.30:
        return "stem"
    if birth < 0.50:
        return "leaves"
    if birth < 0.68:
        return "bud"
    if birth < 0.86:
        return "petals"
    return "bloom"


def animate(cells, order, color, speed, hold):
    total = len(order)
    revealed = set()
    duration = 10.0 / max(0.15, speed)
    start = time.perf_counter()
    shown = 0
    sys.stdout.write("\033[?1049h\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while shown < total:
            elapsed = time.perf_counter() - start
            target = total if elapsed >= duration else max(shown + 1, int(total * elapsed / duration))
            flash = set()
            while shown < target and shown < total:
                _birth, y, x = order[shown]
                revealed.add((y, x))
                flash.add((y, x))
                shown += 1
            pct = int(100 * shown / total) if total else 100
            birth = order[shown - 1][0] if shown else 0.0
            caption = "building  %3d%%   %s" % (pct, stage_name(birth))
            paint(render_lines(cells, revealed, color, caption, flash))
            time.sleep(0.02)
            paint(render_lines(cells, revealed, color, caption))

        caption = "%s    %d glyphs" % (TITLE, total)
        paint(render_lines(cells, revealed, color, caption))
        if hold is None:
            sys.stdout.write("\033[%d;1H" % len(cells))
            prompt = "enter to close"
            if color:
                sys.stdout.write("\033[38;2;140;140;150m" + prompt + "\033[0m")
            else:
                sys.stdout.write(prompt)
            sys.stdout.flush()
            try:
                input()
            except EOFError:
                pass
        elif hold > 0:
            time.sleep(hold)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[0m\033[?25h\033[?1049l")
        sys.stdout.flush()


def wants_color(args):
    if args.no_color or os.environ.get("NO_COLOR") is not None:
        return False
    return sys.stdout.isatty()


def main(argv=None):
    args = parse_args(argv)
    if args.speed <= 0:
        print("rose.py: --speed must be greater than 0", file=sys.stderr)
        return 2
    if args.size <= 0:
        print("rose.py: --size must be greater than 0", file=sys.stderr)
        return 2

    enable_terminal()
    width, height = canvas_size(args)
    size = clamp(args.size, 0.4, 1.8)
    tris = build_rose(args.seed)
    cells, order = project_rose(tris, width, height, size=size)
    color = wants_color(args)

    if args.no_anim or not sys.stdout.isatty():
        revealed = set((y, x) for _b, y, x in order)
        caption = "%s    %d glyphs" % (TITLE, len(order))
        # Colour a still only when it is going to a terminal.
        sys.stdout.write("\n".join(render_lines(cells, revealed, color, caption)))
        sys.stdout.write("\n")
        return 0

    animate(cells, order, color, args.speed, args.hold)
    return 0


if __name__ == "__main__":
    sys.exit(main())
