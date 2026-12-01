"""NameReader's recogniser does not turn text round: 20261201-094143, "Sudowoodo" read "opoomopns" for 11.6 s."""
import importlib.util
import unittest

from pogo import android_screen as screen


@unittest.skipIf(importlib.util.find_spec("rapidocr_onnxruntime") is None, "no RapidOCR here")
class Upright(unittest.TestCase):
    def test_no_turning(self):
        self.assertFalse(screen.NameReader._new_ocr().use_angle_cls)


if __name__ == "__main__":
    unittest.main()
