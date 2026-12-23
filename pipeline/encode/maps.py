"""Linear, chart-aware filtering. Input EXR and DDS rows both start at the top."""
import argparse
import json
import math
import struct
import subprocess
import time
from pathlib import Path

import numpy as np
import OpenEXR
import psutil
from scipy import ndimage
from scipy.spatial import cKDTree

import planes

TOOLS = Path(__file__).resolve().parents[2] / 'tools'
OpenEXR.set_global_thread_count(4)


def read(path):
    with OpenEXR.File(str(path)) as exr:
        rgb = exr.channels()['RGB'].pixels.astype(np.float32)
    if not np.isfinite(rgb).all():
        raise ValueError(f"Invalid EXR: {path}")
    return rgb.clip(min=0)


def dilate(rgb, mask):
    # Propagate nearest valid texel, never a weighted mix of unrelated charts.
    nearest = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return rgb[tuple(nearest)]


def smaller(rgb, labels):
    # Vote for the most-covered chart in each footprint, then average only its samples.
    def blocks(arr):
        return np.stack([arr[i::2, j::2] for i in range(2) for j in range(2)])

    ids = blocks(labels)
    winner = np.zeros_like(ids[0])
    best = np.zeros_like(winner)
    for key in ids:
        votes = (ids == key).sum(axis=0)
        keep = (key != 0) & (votes > best)
        winner[keep], best[keep] = key[keep], votes[keep]
    total = np.zeros((*winner.shape, 3), np.float32)
    for k in range(4):
        total += rgb[k//2::2, k%2::2] * (ids[k] == winner)[..., None]
    total /= np.maximum(best, 1)[..., None]
    total[winner == 0] = 0
    return total, winner


def invoke(cmd, log):
    while psutil.virtual_memory().available < 1.2 * 2**30:
        time.sleep(5)
    start = time.perf_counter()
    with log.open('ab') as stream:
        process = psutil.Popen(list(map(str, cmd)), stdout=stream, stderr=subprocess.STDOUT)
        peak = 0
        while process.poll() is None:
            try:
                peak = max(peak, process.memory_info().peak_wset)
            except psutil.NoSuchProcess:
                break
            time.sleep(.04)
        if process.wait():
            raise RuntimeError(f"See {log}: {cmd}")
    return time.perf_counter() - start, peak


def filtered(rgb, work):
    h, w, _ = rgb.shape
    src, dst = work / 'input.pfm', work / 'output.pfm'
    with src.open('wb') as f:
        f.write(f"PF\n{w} {h}\n-1.0\n".encode())
        rgb[::-1].tofile(f)
    cost = invoke([TOOLS/'oidn/bin/oidnDenoise.exe', '--device', 'cpu', '--threads', 6,
                   '--filter', 'RTLightmap', '--hdr', src, '--maxmem', 512, '-o', dst], work / 'oidn.log')
    with dst.open('rb') as f:
        if f.readline().strip() != b'PF' or list(map(int, f.readline().split())) != [w, h] or float(f.readline()) >= 0:
            raise ValueError("Invalid output PFM")
        return np.fromfile(f, '<f4').reshape(h, w, 3)[::-1], cost


def within(rgb, labels, radius=3, sigma=1.6, limit=3.):
    """Blur inside each chart only. The network filter would mix the light of neighbouring small parts."""
    pad = radius
    ids = np.pad(labels, pad)
    data = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)))
    h, w = labels.shape
    shifts = [(dy, dx) for dy in range(-pad, pad+1) for dx in range(-pad, pad+1)]

    def gather(source, ceiling=None):
        total, weight = np.zeros_like(rgb), np.zeros(labels.shape, np.float32)
        for dy, dx in shifts:
            same = ids[pad+dy:pad+dy+h, pad+dx:pad+dx+w] == labels
            value = source[pad+dy:pad+dy+h, pad+dx:pad+dx+w]
            if ceiling is not None:
                value = np.minimum(value, ceiling)
            k = same * np.float32(math.exp(-(dx*dx + dy*dy) / (2 * sigma**2)))
            total += value * k[..., None]
            weight += k
        return total / weight[..., None]

    # First pass finds the local level, second pass cuts isolated bright samples before averaging.
    return gather(data, gather(data) * limit)


class Space:
    """Blur over the real surface: neighbours in position and normal, whatever chart they were unwrapped to."""

    def __init__(self, position, normal, mask, near=128, reach=.09, bend=.12):
        # A normal turned by one radian counts as `bend` metres away. Nothing further than `reach` is a neighbour.
        self.mask, self.near, self.reach = mask, near, reach
        self.position, self.normal, self.bend = position, normal, bend
        self.space = np.hstack([position[mask], normal[mask] * bend]).astype(np.float32)
        self.tree = cKDTree(self.space)

    def __call__(self, rgb, where=None, limit=6.):
        """Mean around the texels of `where`. The first pass finds the level that cuts isolated bright samples."""
        source, chosen = rgb[self.mask], slice(None) if where is None else where[self.mask]
        points = self.space[chosen]
        clamped = np.minimum(source, self.gather(source, self.space) * limit) if limit else source
        out = rgb.copy()
        out[self.mask if where is None else where & self.mask] = self.gather(clamped, points)
        return out

    def at(self, rgb, where):
        """The same mean for texels that need not be neighbours of their own: sealed ones find the nearest light or stay black."""
        source = rgb[self.mask]
        clamped = np.minimum(source, self.gather(source, self.space) * 4)
        points = np.hstack([self.position[where], self.normal[where] * self.bend]).astype(np.float32)
        out = np.zeros_like(rgb)
        out[where] = self.gather(clamped, points)
        return out

    def gather(self, values, points):
        parts = []
        for start in range(0, len(points), 40000):
            far, index = self.tree.query(points[start:start + 40000], self.near, distance_upper_bound=self.reach, workers=4)
            found = np.isfinite(far)
            # Charts differ in density, so the width follows the furthest neighbour found, not a size in texels.
            wide = np.maximum(np.where(found, far, 0).max(1, keepdims=True), 1e-6) / 2
            weight = np.exp(-np.square(np.where(found, far, 9.) / wide) / 2).astype(np.float32)
            index[~found] = 0
            parts.append(np.einsum('nk,nkc->nc', weight, values[index]) / np.maximum(weight.sum(1, keepdims=True), 1e-12))
        return np.concatenate(parts)


def denoise(rgb, labels, work, atlas, alone=48, seam=4):
    """Large charts go one by one through the network filter, small ones through the blur, then edges are stitched."""
    files = [work / f'{atlas}.{kind}.npy' for kind in ('position', 'normal')]
    space = Space(*map(np.load, files), labels > 0) if all(f.exists() for f in files) else None
    target = np.where(labels[..., None] > 0, space(rgb) if space else within(rgb, labels), 0)
    elapsed, peak, large = 0., 0, 0
    for index, bounds in enumerate(ndimage.find_objects(labels), 1):
        if min(s.stop - s.start for s in bounds) < alone:
            continue
        large += 1
        mask = labels[bounds] == index
        # Extend the chart edge into the filter halo.
        patch = np.pad(dilate(rgb[bounds], mask), ((16, 16), (16, 16), (0, 0)), mode='reflect')
        clean, (t, mem) = filtered(patch, work)
        elapsed += t
        peak = max(peak, mem)
        target[bounds][mask] = clean[16:-16, 16:-16][mask]
    if space:
        # Two charts that meet on the surface were filtered apart: fade both to their common mean.
        inside = ndimage.distance_transform_edt(np.pad(ndimage.minimum_filter(labels, 3) == ndimage.maximum_filter(labels, 3), 1))[1:-1, 1:-1]
        edge = (labels > 0) & (inside < seam)
        keep = np.clip(inside / seam, 0, 1)[..., None]
        target = np.where(edge[..., None], space(target, edge, None) * (1 - keep) + target * keep, target).astype(np.float32)
    print(f"OIDN {elapsed:.2f}s, {large} charts alone, peak {peak/2**20:.1f} MiB", flush=True)
    return target


def denoise_planes(rgb, labels, work, atlas):
    """Flat surfaces as whole pictures, see planes.py. What is curved or small takes the blur over the real surface."""
    position, normal = (np.load(work / f'{atlas}.{kind}.npy') for kind in ('position', 'normal'))
    mask = labels > 0
    clean, done = planes.clean(rgb, position, normal, mask, lambda picture: filtered(picture, work)[0])
    # Texels sealed by another object are black and must not darken their neighbours.
    alive = mask & (rgb.max(2) > planes.DEAD)
    rest = mask & ~done
    if rest.any():
        clean = np.where(rest[..., None], Space(position, normal, alive, near=192, reach=.1).at(rgb, rest), clean)
    return np.where(mask[..., None], clean, 0).astype(np.float32)


def dds(path, rgb, labels=None):
    h, w = rgb.shape[:2]
    levels = w.bit_length() if labels is not None else 1
    # DDS_HEADER and DDS_HEADER_DXT10, DXGI_FORMAT_R16G16B16A16_FLOAT.
    header = [124, 0x100f | (0x20000 if levels > 1 else 0), h, w, w*8, 0, levels, *([0]*11),
              32, 4, int.from_bytes(b'DX10', 'little'), *([0]*5),
              0x401008 if levels > 1 else 0x1000, 0, 0, 0, 0, 10, 3, 0, 1, 0]
    with path.open('wb') as file:
        file.write(struct.pack('<4s36I', b'DDS ', *header))
        for level in range(levels):
            rgba = np.ones((*rgb.shape[:2], 4), '<f2')
            rgba[..., :3] = rgb if labels is None else dilate(rgb, labels > 0)
            if not np.isfinite(rgba).all():
                raise ValueError("Invalid HDR output")
            rgba.tofile(file)
            if level + 1 < levels:
                rgb, labels = smaller(rgb, labels)


def encode(path, out, quality):
    elapsed, peak = invoke([TOOLS/'basisu/bin/basisu.exe', '-ktx2', '-uastc_hdr_4x4',
                            '-uastc_level', quality, '-linear', '-max_threads', 6,
                            '-file', path, '-output_file', out], path.parent/'basis.log')
    data = out.read_bytes()
    levels, compression, offset = struct.unpack_from('<III', data, 40)
    if data[offset+12] != 167 or compression != 2:
        raise ValueError(f"Unexpected KTX2 DFD {data[offset+12]} or compression {compression}")
    print(f"{out.name}: {len(data)} bytes, {levels} levels, {elapsed:.2f}s peak {peak/2**20:.1f} MiB", flush=True)
    return levels


def atlas_files(work, out, atlas, quality, gain, how):
    rgb = read(work / f'{atlas}.exr') * gain
    labels, count = ndimage.label(np.load(work / f'{atlas}.mask.npy'), structure=np.ones((3, 3)))
    print(f"{atlas}: {count} charts, max {rgb.max():.3f}", flush=True)
    rgb = (denoise_planes if how == 'planes' else denoise)(rgb, labels, work, atlas)
    OpenEXR.File({}, {'RGB': rgb.astype(np.float16)}).write(str(work / f'{atlas}.clean.exr'))
    entry = dict(id=atlas, intensity=math.pi)
    for tier in ['high', 'low']:
        size = len(rgb)
        suffix = f'{size//1024}k' if size >= 1024 else str(size)
        entry[tier] = f'{atlas}.{suffix}.ktx2'
        src = work / (entry[tier]+'.dds')
        dds(src, rgb, labels)
        if encode(src, out / entry[tier], quality) != size.bit_length():
            raise ValueError("Missing mip levels")
        if tier == 'high':
            rgb, labels = smaller(rgb, labels)
    return entry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--quality", type=int, default=1)
    parser.add_argument("--filter", choices=["charts", "planes"], default="charts")
    parser.add_argument("--white", default="1,1,1", help="Camera white balance: gain of the baked light per channel")
    args = parser.parse_args()
    work, out = args.work, args.out
    gain = np.array([float(v) for v in args.white.split(',')], np.float32)
    out.mkdir(parents=True, exist_ok=True)
    ids = json.loads((work / 'atlases.json').read_text())
    maps = [atlas_files(work, out, key, args.quality, gain, args.filter) for key in ids]
    probe = json.loads((work / 'probe.json').read_text())
    probe['url'] = 'probe.ktx2'
    # A three.js equirectangular map uses v=1 for the zenith. KTX2 has
    # flipY=false, so store the south pole first (opposite to glTF UVs).
    dds(work/'probe.dds', read(work/'probe.exr')[::-1] * gain)
    encode(work/'probe.dds', out/probe['url'], args.quality)
    manifest = dict(version=1, model='room.glb', lightmaps=maps, probe=probe, exposure=1.)
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
