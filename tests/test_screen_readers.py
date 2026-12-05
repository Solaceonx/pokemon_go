"""Task 57: the fitted screen readers' pictures, numbers and files (pogo/screen_readers.py)."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from pogo import screen_readers as sr


class Pictures(unittest.TestCase):
    def test_sizes(self):
        a = np.zeros((1200, 540, 3), np.uint8)
        self.assertEqual(sr.top_crop(a).shape, (24, 24, 3))
        self.assertEqual(sr.thumb(a).shape, (40, 18, 3))

    def test_shrink_is_the_block_mean(self):
        a = np.zeros((10, 10, 3), np.uint8)
        a[:5, :5] = 100
        s = sr.shrink(a, 5)
        self.assertEqual(int(s[0, 0, 0]), 100)
        self.assertEqual(int(s[1, 1, 0]), 0)

    def test_features_take_off_the_mean(self):
        f = sr.features(np.full((2, 4, 4, 3), 51, np.uint8))
        self.assertEqual(f.shape, (2, 96))
        self.assertTrue(np.allclose(f[:, 48:], 0.0))


class Files(unittest.TestCase):
    def test_linear_from_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "r.npz"
            n = 2 * 24 * 24 * 3
            w = np.zeros(n, np.float32)
            w[0] = 1.0
            np.savez(p, w=w, b=np.float32(0), mu=np.zeros(n, np.float32), sd=np.ones(n, np.float32), cut=np.float32(0.5))
            r = sr.Linear(p)
            pics = np.zeros((2, 24, 24, 3), np.uint8)
            pics[1, 0, 0, 0] = 255
            self.assertEqual(list(r(pics)), [False, True])

    def test_no_file_no_answer(self):
        saved = sr.DATA
        sr._loaded.pop("nothing", None)
        try:
            sr.DATA = Path("/nonexistent")
            self.assertIsNone(sr.reader("nothing"))
        finally:
            sr.DATA = saved
            sr._loaded.pop("nothing", None)


if __name__ == "__main__":
    unittest.main()
