"""Exercise GPU selection when an actual NVIDIA device is unavailable."""
import unittest
from types import SimpleNamespace as Record
from studio.render import select_device


class Selection(unittest.TestCase):
    def setUp(self):
        self.scene = Record(cycles=Record(device="CPU"))
        self.cpu = Record(type="CPU", name="CPU", use=True)
        self.devices = {}
        self.prefs = Record(get_devices_for_type=lambda kind: self.devices.get(kind, []))
        self.bpy = Record(context=Record(preferences=Record(addons={"cycles":Record(preferences=self.prefs)})))

    def test_no_gpu(self):
        with self.assertRaises(RuntimeError):
            select_device(self.bpy, self.scene, "NVIDIA")

    def test_cuda_without_optix(self):
        self.devices["CUDA"] = [Record(type="CUDA", name="GPU"), self.cpu]
        self.assertEqual(select_device(self.bpy, self.scene, "NVIDIA"), ("CUDA", ["GPU"]))
        self.assertFalse(self.cpu.use)
        self.assertEqual(self.scene.cycles.device, "GPU")

    def test_optix_first(self):
        for kind in ("CUDA", "OPTIX"):
            self.devices[kind] = [Record(type=kind, name=kind), self.cpu]
        self.assertEqual(select_device(self.bpy, self.scene, "NVIDIA"), ("OPTIX", ["OPTIX"]))
