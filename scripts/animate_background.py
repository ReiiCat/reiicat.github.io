"""Render a silent 2D loop of the original cats, without an external AI service.

Optional authoring dependencies: Pillow, numpy, imageio-ffmpeg.
These are not needed to build, publish or view the website.
"""
import math
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FPS = 30
DURATION = 8
STEP = 16


def main():
    original = Image.open(ROOT / 'assets/reiicat-original.jpg').convert('RGB')
    width, height = original.size
    xs = np.arange(0, width + STEP, STEP).clip(0, width)
    ys = np.arange(0, height + STEP, STEP).clip(0, height)
    x, y = np.meshgrid(xs, ys)

    def soft_region(cx, cy, rx, ry):
        radius = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        # Compact support keeps the surrounding room completely still.
        return np.maximum(0, 1 - radius) ** 2

    bodies = [
        soft_region(544, 303, 143, 156),
        soft_region(831, 324, 145, 133),
    ]
    heads = [
        soft_region(546, 221, 160, 129),
        soft_region(837, 250, 154, 119),
    ]
    tails = [
        soft_region(409, 354, 53, 87),
        soft_region(701, 374, 43, 74),
    ]
    output = ROOT / 'assets/reiicat-loop.mp4'
    writer = imageio_ffmpeg.write_frames(
        str(output), (width, height), fps=FPS, codec='libx264',
        pix_fmt_in='rgb24', pix_fmt_out='yuv420p', quality=None,
        output_params=['-crf', '21', '-preset', 'medium',
                       '-movflags', '+faststart', '-an'],
    )
    writer.send(None)
    try:
        for frame in range(FPS * DURATION):
            phase = math.tau * frame / (FPS * DURATION)
            dx = np.zeros_like(x, dtype=float)
            dy = np.zeros_like(y, dtype=float)
            for i, (body, head, tail) in enumerate(zip(bodies, heads, tails)):
                offset = i * .8
                breath = math.sin(phase * 2 + offset) - math.sin(offset)
                sway = math.sin(phase + offset) - math.sin(offset)
                # Gentle breathing, a small head tilt and independent tail sways.
                dy += body * breath * 2.8
                dx += head * sway * (5 if i == 0 else -5)
                dy += head * (math.cos(phase) - 1) * 1.7
                dx += tail * math.sin(phase * 2) * (10 if i == 0 else -9)
                dy += tail * (math.cos(phase * 2) - 1) * 2
            source_x, source_y = x - dx, y - dy
            mesh = []
            for row in range(len(ys) - 1):
                for col in range(len(xs) - 1):
                    box = (int(xs[col]), int(ys[row]),
                           int(xs[col + 1]), int(ys[row + 1]))
                    corners = [(row, col), (row + 1, col),
                               (row + 1, col + 1), (row, col + 1)]
                    quad = tuple(float(value) for r, c in corners
                                 for value in (source_x[r, c], source_y[r, c]))
                    mesh.append((box, quad))
            image = original.transform(original.size, Image.Transform.MESH, mesh,
                                       resample=Image.Resampling.BICUBIC)
            writer.send(image.tobytes())
    finally:
        writer.close()
    print(f'Rendered {output}: {DURATION}s, {FPS}fps, {width}x{height}')


if __name__ == '__main__':
    main()
