"""Make the NVIDIA CUDA libraries installed with pip visible on Windows.

faster-whisper runs on the GPU through CTranslate2, which needs cuBLAS and
cuDNN. The nvidia-cublas-cu12 and nvidia-cudnn-cu12 packages put those DLLs in
site-packages/nvidia/<name>/bin, but Windows does not look there by itself.
Call add_cuda_libs() before loading a Whisper model. It does nothing on other
systems or when the packages are not installed (CPU-only machines and CI).
"""

import os
import sys
from importlib.util import find_spec
from pathlib import Path


def add_cuda_libs() -> list[Path]:
    """Add the pip-installed NVIDIA DLL folders to the search path and return them."""
    if sys.platform != "win32":
        return []

    spec = find_spec("nvidia")
    if spec is None or not spec.submodule_search_locations:
        return []

    added = []
    for root in spec.submodule_search_locations:
        for bin_dir in sorted(Path(root).glob("*/bin")):
            os.add_dll_directory(str(bin_dir))
            os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
            added.append(bin_dir)
    return added
