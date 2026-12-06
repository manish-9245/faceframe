"""Hardware selection: use the Apple Neural Engine / GPU (CoreML) or CUDA when present, otherwise CPU."""
import onnxruntime as ort

def providers() -> list[str]:
    have = ort.get_available_providers()
    return [p for p in ("CUDAExecutionProvider", "CoreMLExecutionProvider") if p in have] + ["CPUExecutionProvider"]
