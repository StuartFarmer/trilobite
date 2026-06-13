from __future__ import annotations

from pathlib import Path

from Cython.Build import cythonize
from setuptools import Extension, setup


ROOT = Path(__file__).resolve().parent

extensions = [
    Extension(
        "trilobite_sim_cython.strategies",
        [str(ROOT / "trilobite_sim_cython" / "strategies.pyx")],
    ),
    Extension(
        "trilobite_sim_cython.typed_replay",
        [str(ROOT / "trilobite_sim_cython" / "typed_replay.pyx")],
    ),
    Extension(
        "trilobite_sim_cython.queue_backend",
        [str(ROOT / "trilobite_sim_cython" / "queue_backend.pyx")],
        language="c++",
    ),
]

setup(
    name="trilobite-sim-cython",
    version="0.1.0",
    packages=["trilobite_sim_cython"],
    ext_modules=cythonize(
        extensions,
        compiler_directives={
            "boundscheck": False,
            "language_level": "3",
            "wraparound": False,
        },
    ),
    zip_safe=False,
)
