"""Run an ONNX model on the C7x/MMA accelerator of the T3 Gemstone O1 (TIDL), or on the CPU.

Uses the ONNX Runtime build that ships with the T3 Gemstone edge-AI packages
(``TIDLExecutionProvider``). Compile the model with TI's edgeai-tidl-tools first; pass the folder
with the compiled artifacts as ``artifacts``. Without artifacts or without the TIDL provider the
model runs on the Cortex-A53 cores.
"""
from __future__ import annotations

import os
import time
from typing import Any


class Model:
    """An ONNX model.

    >>> from gemstone import Model
    >>> m = Model("mobilenet_v2.onnx", artifacts="tidl_artifacts/")   # C7x when possible
    >>> y = m.run(x)                 # x: numpy array shaped like the model input
    >>> m.on_accelerator             # True if TIDL took the model
    """

    def __init__(self, path: str, artifacts: str | None = None, device: str = "auto") -> None:
        if device not in ("auto", "tidl", "cpu"):
            raise ValueError("device must be 'auto', 'tidl' or 'cpu'")
        try:
            import onnxruntime as ort  # type: ignore
        except ImportError as e:
            raise ImportError("Model needs onnxruntime (preinstalled with t3-gem-o1-edgeai on the board; "
                              "`pip install onnxruntime` elsewhere)") from e
        self.path = path
        providers: list[Any] = ["CPUExecutionProvider"]
        options: list[dict] = [{}]
        tidl_ok = (artifacts is not None and os.path.isdir(artifacts)
                   and "TIDLExecutionProvider" in ort.get_available_providers())
        if device == "tidl" and not tidl_ok:
            raise RuntimeError("device='tidl' needs compiled artifacts and the TIDLExecutionProvider")
        if device != "cpu" and tidl_ok:
            providers = ["TIDLExecutionProvider", "CPUExecutionProvider"]
            options = [{"artifacts_folder": artifacts, "debug_level": 0}, {}]
        self.session = ort.InferenceSession(path, providers=providers, provider_options=options)
        self.on_accelerator = "TIDLExecutionProvider" in self.session.get_providers()
        self.input_names = [i.name for i in self.session.get_inputs()]
        self.input_shapes = [i.shape for i in self.session.get_inputs()]
        self.last_latency_ms: float | None = None

    def run(self, *inputs: Any) -> list[Any]:
        """Run once. Positional inputs follow the model's input order. Returns all outputs."""
        feed = dict(zip(self.input_names, inputs))
        t0 = time.perf_counter()
        out = self.session.run(None, feed)
        self.last_latency_ms = (time.perf_counter() - t0) * 1000.0
        return out

    def benchmark(self, *inputs: Any, warmup: int = 10, runs: int = 100) -> dict[str, float]:
        """Latency statistics in milliseconds (p50, p99, mean) over `runs` calls after `warmup`."""
        for _ in range(warmup):
            self.run(*inputs)
        times = []
        for _ in range(runs):
            self.run(*inputs)
            times.append(self.last_latency_ms)
        times.sort()
        return {"p50_ms": times[len(times) // 2], "p99_ms": times[min(len(times) - 1, int(0.99 * len(times)))],
                "mean_ms": sum(times) / len(times), "runs": float(runs)}
