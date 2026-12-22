"""Linear camera ground truth and deterministic CPU / oneAPI crop."""
import argparse
import sys
import time
from pathlib import Path

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--samples", type=int, required=True)
parser.add_argument("--device", choices=["CPU", "ONEAPI"], default="CPU")
parser.add_argument("--crop", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
scene = bpy.context.scene
settings = scene.cycles
settings.device = "CPU"
settings.samples = args.samples
settings.use_denoising = False
settings.use_adaptive_sampling = False
settings.seed = 42
render = scene.render
render.image_settings.file_format = "OPEN_EXR"
render.image_settings.color_depth = "32"
render.image_settings.color_mode = "RGB"
render.filepath = str(args.out / "cycles.exr")
if args.crop:
    devices = bpy.context.preferences.addons["cycles"].preferences
    found = devices.get_devices_for_type("ONEAPI")
    print("Devices", [(d.name, d.type) for d in found], flush=True)
    if args.device == "ONEAPI":
        devices.compute_device_type = "ONEAPI"
        if not any(d.type == "ONEAPI" for d in found):
            raise ValueError("No oneAPI device")
        for device in found:
            device.use = device.type == 'ONEAPI'
        settings.device = "GPU"
    render.use_border = render.use_crop_to_border = True
    render.border_min_x, render.border_max_x = .35, .65
    render.border_min_y, render.border_max_y = .25, .75
    render.filepath = str(args.out / (args.device + ".exr"))
else:
    # Preserve the actual floor BRDF. Subtract glossy radiance from Combined
    # in linear space, keeping its Fresnel attenuation of diffuse radiance.
    layer = bpy.context.view_layer
    layer.use_pass_glossy_direct = True
    layer.use_pass_glossy_indirect = True
    layer.use_pass_glossy_color = True
    render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    render.image_settings.color_depth = "32"
start = time.perf_counter()
bpy.ops.render.render(write_still=True)
print(f"CAMERA {args.device}: {time.perf_counter() - start:.3f}s")
