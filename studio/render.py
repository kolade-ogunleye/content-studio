"""Manifest-driven Blender Cycles rendering with deterministic per-frame receipts."""
import argparse
import hashlib
import json
import re
import sys
import uuid
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def checked_integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field} must be an integer in [{low}, {high}]")
    return value


def load_shot(manifest, shot):
    manifest = manifest.resolve(strict=True)
    doc = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if doc.get("version") != 1 or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", shot):
        raise ValueError("Expected manifest version 1 and a plain shot identifier")
    if re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", shot):
        raise ValueError("Reserved Windows device name")
    spec = doc["shots"][shot]
    source = (manifest.parent / spec["scene"]).resolve(strict=True)
    if not source.is_relative_to(manifest.parent) or source.suffix.lower() != ".blend" or not source.is_file():
        raise ValueError("Scene must be a Blender file inside the project")
    start = checked_integer(spec["start"], 1, 1000000, "start")
    end = checked_integer(spec["end"], start, 1000000, "end")
    checked_integer(spec["width"], 16, 16384, "width")
    checked_integer(spec["height"], 16, 16384, "height")
    checked_integer(spec["fps"], 1, 240, "fps")
    if not isinstance(spec["camera"], str) or not spec["camera"].strip():
        raise ValueError("Missing camera")
    return source, spec, start, end


def parse(args):
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True, type=Path)
    p.add_argument("--shot", required=True)
    p.add_argument("--device", choices=["CPU", "NVIDIA", "OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"], default="CPU")
    p.add_argument("--range", type=int, nargs=2, metavar=("FIRST", "LAST"))
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--percent", type=int, default=100)
    p.add_argument("--format", choices=["PNG", "OPEN_EXR"], default="PNG")
    p.add_argument("--inspect", action="store_true")
    p.add_argument("--revision", default="1", help="Change when external dependencies change")
    a = p.parse_args(args)
    checked_integer(a.samples, 1, 8192, "samples")
    checked_integer(a.percent, 1, 100, "percent")
    src, spec, first, last = load_shot(a.project, a.shot)
    lo, hi = a.range or (first, last)
    if not first <= lo <= hi <= last:
        raise ValueError("Frame request outside the shot")
    return a, src, spec, lo, hi


def select_device(bpy, scene, requested):
    if requested == "CPU":
        scene.cycles.device = "CPU"
        return "CPU", []
    prefs = bpy.context.preferences.addons["cycles"].preferences
    candidates = ["OPTIX", "CUDA"] if requested == "NVIDIA" else [requested]
    for backend in candidates:
        try:
            prefs.compute_device_type = backend
            available = prefs.get_devices_for_type(backend)
        except (TypeError, RuntimeError):
            continue
        names = []
        for device in available:
            device.use = device.type == backend
            if device.use:
                names.append(device.name)
        if names:
            scene.cycles.device = "GPU"
            return backend, names
    raise RuntimeError(f"Cycles could not find a {requested} device. Check Blender preferences and the GPU driver.")


def complete(frame, number, key):
    receipt = frame.with_suffix(frame.suffix + ".json")
    if not frame.is_file() or frame.stat().st_size == 0 or not receipt.is_file():
        return False
    try:
        record = json.loads(receipt.read_text(encoding="utf-8"))
        return record == {"frame": number, "recipe": key, "sha256": digest(frame)}
    except (OSError, ValueError):
        return False


def main(args):
    import bpy
    a, source, job, start, end = parse(args)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    camera = scene.objects.get(job["camera"])
    if not camera or camera.type != "CAMERA":
        raise ValueError(f"Unknown camera {job['camera']!r}")
    scene.camera = camera
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = job["width"], job["height"]
    r.resolution_percentage = a.percent
    r.fps, r.fps_base = job["fps"], 1.0
    r.use_sequencer = False
    r.use_persistent_data = True
    r.use_border = False
    r.use_compositing = False
    r.use_motion_blur = False
    r.image_settings.file_format = a.format
    r.image_settings.color_depth = "16"
    r.image_settings.color_mode = "RGB"
    if a.format == "OPEN_EXR":
        r.image_settings.exr_codec = "ZIP"
    c = scene.cycles
    c.samples = a.samples
    c.use_denoising = False
    c.use_preview_denoising = False
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .012
    c.adaptive_min_samples = min(24, a.samples)
    backend, names = select_device(bpy, scene, a.device)
    recipe = dict(scene=digest(source), camera=camera.name, shot=a.shot, fps=job["fps"],
                  width=r.resolution_x, height=r.resolution_y, percent=a.percent,
                  samples=a.samples, backend=backend, devices=names, format=a.format,
                  blender=bpy.app.version_string, renderer=digest(Path(__file__)),
                  revision=a.revision)
    settings = json.dumps(recipe, sort_keys=True, indent=2)
    key = hashlib.sha256(settings.encode()).hexdigest()[:16]
    dest = a.project.resolve().parent / "output" / a.shot / key
    print(settings, "Output", dest, flush=True)
    if a.inspect:
        return
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "recipe.json").write_text(settings, encoding="utf-8")
    for n in range(start, end+1):
        file = dest / (f"{n:06d}" + r.file_extension)
        if complete(file, n, key):
            print("Verified", file.name, flush=True)
            continue
        scene.frame_set(n)
        scene.camera = camera
        work = dest / (f"working-{uuid.uuid4().hex}-" + file.name)
        r.filepath = str(work)
        try:
            status = bpy.ops.render.render(write_still=True)
            if "FINISHED" not in status or not work.is_file() or work.stat().st_size == 0:
                raise RuntimeError(f"Frame {n} did not finish")
            work.replace(file)
        finally:
            work.unlink(missing_ok=True)
        receipt = {"frame": n, "recipe": key, "sha256": digest(file)}
        file.with_suffix(file.suffix + ".json").write_text(json.dumps(receipt), encoding="utf-8")
        print("Rendered", file.name, flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--")+1:])
