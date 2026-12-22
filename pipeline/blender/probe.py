"""Render an equirectangular probe from a point given in glTF meters."""
import argparse
import math
import sys
from pathlib import Path

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("--center", type=float, nargs=3, required=True)
parser.add_argument("--width", type=int, required=True)
parser.add_argument("--samples", type=int, required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.denoising_use_gpu = False
x, y, z = args.center
# Three's equirectangular seam is at -X, the center ray points to +X.
bpy.ops.object.camera_add(location=(x, -z, y), rotation=(math.pi/2, 0, -math.pi/2))
scene.camera = camera = bpy.context.object
camera.data.type = 'PANO'
camera.data.panorama_type = 'EQUIRECTANGULAR'
render = scene.render
render.use_border = False
render.use_compositing = False
render.film_transparent = False
render.resolution_percentage = 100
render.resolution_x = args.width
render.resolution_y = args.width // 2
render.image_settings.file_format = 'OPEN_EXR'
render.image_settings.color_depth = '16'
render.image_settings.color_mode = 'RGB'
render.filepath = str(args.out / "probe.exr")
bpy.ops.render.render(write_still=True)
