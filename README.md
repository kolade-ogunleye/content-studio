# Content Studio

Run reproducible Blender renders for independent productions using the same tools. Each production provides its own scenes and a small JSON manifest. The studio can render one shot for a vertical short, a square portrait for a cover, or a widescreen sequence for a longer cut.

## Start a project

Use a separate project folder next to this checkout. Copy [the example](examples/project.json) into that folder as `project.json`. Save a trusted Blender scene at `scenes/intro.blend` in the project folder. Set the camera name, frame range, frame rate, width and height to match the scene. The example names a camera called `Camera`.

The reference build runs Blender 4.3.2 and its bundled Python. The renderer has no external Python dependencies. Blender 4.3.2 is the tested version. Run a small comparison before changing versions.

## Windows with NVIDIA

Run PowerShell from this checkout. Inspect the detected device, then render one small frame.

```powershell
.\Render.ps1 -Project ..\my-show\project.json -Shot intro -Inspect
.\Render.ps1 -Project ..\my-show\project.json -Shot intro -First 1 -Last 1 -Percent 25 -Samples 8
```

Use `-Blender 'D:\Applications\Blender\blender.exe'` to select a specific installation. The NVIDIA preset tries OptiX then CUDA during device discovery and stops if neither is available. If the reported OptiX device cannot complete the test, try `-Device CUDA`. For a deliberate processor-only run use `-Device CPU`. No driver settings or PowerShell policies are changed.

Render the sequence to individual half-float OpenEXR files after the sample looks right.

```powershell
.\Render.ps1 -Project ..\my-show\project.json -Shot intro -Samples 256 -Format OPEN_EXR
```

## Direct Blender command

From the repository root, the equivalent CPU smoke test is

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python studio/render.py -- --project ../my-show/project.json --shot intro --device CPU --range 1 1 --percent 25 --samples 8
```

The render settings disable denoising, motion blur, compositor and video sequencer output. This produces individual camera frames for review and finishing. A shot's frame rate sets playback speed and each selected timeline frame is evaluated as authored. Changing it does not retime actions.

## Recover a render

Each run writes into the project's `output/<shot>/<recipe>` directory. The recipe records the scene digest, render script, Blender version, image settings and device. A second run with matching settings verifies each frame against its receipt and repeats missing or changed frames. Pick a new `-Revision` when linked textures or other external files change. Keep one writer per frame. The renderer does not manage simulations, colour finishing, encoding or audio.

## Verify

Run `python -m unittest discover -s tests -v` in the checkout with Python 3.10 or newer. The unit tests exercise input validation and frame recovery. Use the small Blender render above to check an actual device.

[Project boundaries and extension plan](docs/production.md)
