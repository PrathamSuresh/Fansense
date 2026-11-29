"""
SMOKE TEST ONLY.

Synthetic tensors and random values in this file are used exclusively to verify
shape and tensor contracts. They must never be treated as dataset or evaluation
results.
"""
import unittest

import numpy as np


class SyntheticTensorShapeSmokeTest(unittest.TestCase):
    def test_synthetic_window_shape_contract(self):
        X = np.random.randn(8, 100, 52).astype(np.float32)
        y = np.random.randint(0, 2, (8,))

        self.assertEqual(X.shape, (8, 100, 52))
        self.assertEqual(y.shape, (8,))
        self.assertEqual(X.dtype, np.float32)


if __name__ == "__main__":
    unittest.main()
