"""Custom Hatch build hook to compile MYSTRAN and bundle the executable.

MYSTRAN uses CMake + gfortran. This hook:
1. Runs cmake + make inside upstream/ to build the mystran binary
2. Copies the binary into the wheel as package data
3. Marks the wheel as platform-specific

For cibuildwheel, the binary is pre-built by `before-all` and this hook
just copies it.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class MystranBuildHook(BuildHookInterface):
    PLUGIN_NAME = "mystran-build"

    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        """Compile mystran and bundle it into the wheel."""
        # For editable (dev) installs, skip everything
        if version == "editable":
            return

        root = Path(self.root)
        upstream_dir = root / "upstream"
        is_windows = platform.system() == "Windows"
        exe_name = "mystran.exe" if is_windows else "mystran"

        # Target location inside the package
        pkg_bin = root / "src" / "mystran" / "_data" / "bin"
        pkg_bin.mkdir(parents=True, exist_ok=True)
        exe_dest = pkg_bin / exe_name

        # Look for pre-built binary (from cibuildwheel before-all or manual build)
        prebuilt_env = os.environ.get("MYSTRAN_PREBUILT_EXE")
        binaries_dir = upstream_dir / "Binaries"
        prebuilt_cmake = binaries_dir / exe_name

        if prebuilt_env and Path(prebuilt_env).exists():
            print(f"Using pre-built executable from env: {prebuilt_env}")
            shutil.copy2(prebuilt_env, exe_dest)
        elif prebuilt_cmake.exists():
            print(f"Copying pre-built executable from {prebuilt_cmake}")
            shutil.copy2(prebuilt_cmake, exe_dest)
        elif not exe_dest.exists():
            self._build_mystran(upstream_dir, exe_dest, is_windows)
        else:
            print(f"Executable already at {exe_dest}")

        # Make executable on Unix
        if not is_windows:
            exe_dest.chmod(0o755)

        # Tell hatch to include the binary directory
        build_data["force_include"] = {
            str(pkg_bin): "mystran/_data/bin",
        }

        # Mark wheel as platform-specific (contains native binary)
        build_data["pure_python"] = False
        build_data["infer_tag"] = False

        from packaging.tags import sys_tags

        tag = next(
            t
            for t in sys_tags()
            if "manylinux" not in t.platform and "musllinux" not in t.platform
        )
        build_data["tag"] = f"py3-none-{tag.platform}"

    def _build_mystran(
        self, upstream_dir: Path, exe_dest: Path, is_windows: bool
    ) -> None:
        """Build MYSTRAN from source using CMake."""
        print("Building MYSTRAN from source...")

        build_dir = upstream_dir / "_build"
        build_dir.mkdir(exist_ok=True)

        # Determine static link flags
        # Critical: static-link libgfortran to avoid auditwheel corruption
        # and runtime dependency issues on end-user machines.
        if is_windows:
            static_flags = "-static -static-libgcc"
        else:
            static_flags = "-static-libgfortran -static-libgcc"

        # CMake configure
        cmake_args = [
            "cmake",
            "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_EXE_LINKER_FLAGS={static_flags}",
            str(upstream_dir),
        ]

        if is_windows:
            cmake_args.insert(1, '-G')
            cmake_args.insert(2, 'MinGW Makefiles')

        print(f"  CMake configure: {' '.join(cmake_args)}")
        result = subprocess.run(
            cmake_args, cwd=build_dir, capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"CMake configure failed (rc={result.returncode}):\n"
                f"{result.stderr[-2000:]}"
            )

        # CMake build
        ncpu = os.cpu_count() or 1
        build_cmd = ["cmake", "--build", ".", f"-j{ncpu}"]
        print(f"  CMake build with {ncpu} cores...")
        result = subprocess.run(
            build_cmd, cwd=build_dir, capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"CMake build failed (rc={result.returncode}):\n"
                f"{result.stderr[-2000:]}"
            )

        # The binary is placed in upstream/Binaries/mystran by CMakeLists.txt
        built_exe = upstream_dir / "Binaries" / ("mystran.exe" if is_windows else "mystran")
        if not built_exe.exists():
            raise RuntimeError(
                f"Build completed but executable not found at {built_exe}"
            )

        shutil.copy2(built_exe, exe_dest)
        print(f"  Built and copied: {exe_dest}")
