"""Compare a decoded camera image with the silhouette of the posed MPFB triangles."""
import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion
from squat_portable import SHAPE_SCREEN


SIZE = SHAPE_SCREEN['image_size']
SQUARE = np.ones((SHAPE_SCREEN['patch_width_px'],) * 2, dtype=bool)


def silhouette(points, faces):
    """Rasterize the union at pixel centers. Each triangle contributes horizontal spans."""
    triangles = points[faces]
    order = np.argsort(triangles[:, :, 1], axis=1)
    top, mid, bottom = np.take_along_axis(triangles, order[:, :, None], axis=1).transpose(1, 0, 2)
    changes = np.zeros(SIZE * (SIZE + 1), dtype=np.int32)
    for start, stop in ((top, mid), (mid, bottom)):
        first = np.ceil(start[:, 1] - .5).astype(int)
        count = np.ceil(stop[:, 1] - .5).astype(int) - first
        face = np.repeat(np.arange(len(faces)), count)
        row = np.repeat(first - (np.cumsum(count) - count), count) + np.arange(len(face))
        y = row + .5

        def edge_x(a, b):
            x, y0 = a[face].T
            dx, dy = (b[face] - a[face]).T
            return x + (y - y0) * dx / dy

        a, b = edge_x(top, bottom), edge_x(start, stop)
        left = np.ceil(np.minimum(a, b) - .5).astype(int)
        right = np.ceil(np.maximum(a, b) - .5).astype(int)
        offset = row * (SIZE + 1)
        changes += np.bincount(offset + left, minlength=changes.size).astype(np.int32)
        changes -= np.bincount(offset + right, minlength=changes.size).astype(np.int32)
    return changes.reshape(SIZE, SIZE + 1)[:, :SIZE].cumsum(axis=1) > 0


def disagreements(frame, expected):
    """Find coherent 3×3 patches of missing skin or extra foreground beyond the edge band."""
    caption = slice(-SHAPE_SCREEN['caption_rows'], None)
    if not expected.any() or expected[caption].any():
        raise ValueError('Projected skin is empty or overlaps the capture caption.')
    # The dark blue backdrop and narrow grid lines are independent of the pose.
    # Use the red channel, shared by both the grey skin and orange highlights.
    red = frame[:, :, 0]
    inside = binary_erosion(expected, SQUARE, iterations=SHAPE_SCREEN['edge_band_px'])
    outside = ~binary_dilation(expected, SQUARE, iterations=SHAPE_SCREEN['edge_band_px'])
    missing = binary_erosion(inside & (red < SHAPE_SCREEN['interior_red_below']), SQUARE)
    foreground = outside & (red > SHAPE_SCREEN['exterior_red_above'])
    foreground[caption] = False
    extra = binary_erosion(foreground, SQUARE)
    return missing, extra
