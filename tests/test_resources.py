import os
import tempfile
import unittest
from pathlib import Path
from udisplayer.resources import process_sample


class ResourceTests(unittest.TestCase):
    def test_missing_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(process_sample(123, Path(tmp)))

    def test_proc_and_duplicate_drm_clients(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            p = proc / "123"
            (p / "fdinfo").mkdir(parents=True)
            fields = ["S"] + ["0"] * 21
            fields[11] = "100"
            fields[12] = "50"
            fields[21] = "1024"
            (p / "stat").write_text("123 (ffmpeg (test)) " + " ".join(fields))
            for fd in ("1", "2"):
                (p / "fdinfo" / fd).write_text("drm-driver: i915\ndrm-client-id: 7\ndrm-engine-video: 1000000 ns\n")
            sample = process_sample(123, proc)
            self.assertEqual(sample["cpu_s"], 150 / os.sysconf("SC_CLK_TCK"))
            self.assertEqual(sample["rss_kib"], 1024 * os.sysconf("SC_PAGE_SIZE") // 1024)
            self.assertEqual(sample["gpu_ns"], {"video": 1000000})
            (p / "fdinfo" / "1").unlink()
            (p / "fdinfo" / "2").unlink()
            self.assertIsNone(process_sample(123, proc)["gpu_ns"])
