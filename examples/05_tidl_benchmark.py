"""Time an ONNX model on the C7x accelerator and on the CPU.

usage: python 05_tidl_benchmark.py model.onnx tidl_artifacts/
"""
import sys

import numpy as np

from gemstone import Model

path, artifacts = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
for device in ("auto", "cpu"):
    m = Model(path, artifacts=artifacts, device=device)
    shape = [d if isinstance(d, int) else 1 for d in m.input_shapes[0]]
    x = np.random.default_rng(0).standard_normal(shape).astype(np.float32)
    print(device, "accelerator" if m.on_accelerator else "cpu", m.benchmark(x))
