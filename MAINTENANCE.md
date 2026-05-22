# Maintenance Guide

This document describes how to maintain this project, including updating to new
upstream MYSTRAN releases and building/publishing wheels.

## Project Structure

```
mystran-package/
├── upstream/              # MYSTRAN source (git subtree from upstream repo)
├── src/mystran/           # Python package
│   ├── __init__.py        # Exports get_mystran_binary()
│   └── _data/
│       ├── __init__.py    # get_mystran_binary() implementation
│       └── bin/           # Compiled binary (gitignored, populated at build time)
├── hatch_build.py         # Custom hatch hook: compiles MYSTRAN, bundles binary
├── pyproject.toml         # Package metadata + cibuildwheel config
├── scripts/
│   └── test_cibuildwheel_linux.sh  # Local cibuildwheel test
├── .github/workflows/
│   └── release.yml        # CI: build wheels + publish to PyPI
└── MAINTENANCE.md          # This file
```

## Upstream Update Strategy

The MYSTRAN source is included via `git subtree` under `upstream/`. This makes
it easy to update to new releases without submodule headaches.

### Updating to a New Upstream Release

1. **Fetch the new tag:**

   ```bash
   git fetch upstream --tags
   ```

2. **Merge the new release into the subtree:**

   ```bash
   git subtree pull --prefix=upstream --squash upstream <NEW_TAG> \
       -m "Update MYSTRAN to <NEW_TAG>"
   ```

   For example, for version 19.0.0:
   ```bash
   git subtree pull --prefix=upstream --squash upstream 19.0.0 \
       -m "Update MYSTRAN to v19.0.0"
   ```

3. **Update the version in `pyproject.toml`:**

   Edit `version = "18.0.0"` → `version = "19.0.0"` (or whatever matches).

4. **Test the build locally** (see below).

5. **Commit and push:**

   ```bash
   git add pyproject.toml
   git commit -m "Bump version to 19.0.0"
   git push
   ```

6. **Trigger the release workflow** on GitHub Actions.

### If `git subtree pull` has conflicts

Resolve conflicts normally. The subtree merge should be straightforward since
we don't modify files under `upstream/`.

## Building Locally

### Prerequisites

- gfortran, gcc, g++, cmake, make
- Python 3.12+
- Docker (for cibuildwheel Linux testing)

### Build MYSTRAN from source

```bash
cd upstream
mkdir -p _build && cd _build
cmake -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_EXE_LINKER_FLAGS="-static-libgfortran -static-libgcc" \
      ..
make -j$(nproc)
# Binary is at upstream/Binaries/mystran
```

### Build a Python wheel

```bash
pip install build hatchling packaging
python -m build --wheel
# Wheel is in dist/
```

### Test with cibuildwheel (Linux)

Requires Docker:

```bash
pip install cibuildwheel
./scripts/test_cibuildwheel_linux.sh
# Or for a specific Python:
./scripts/test_cibuildwheel_linux.sh cp312-manylinux_x86_64
```

## Publishing to PyPI

### Via GitHub Actions (recommended)

1. Go to Actions → "Build & Publish Wheels"
2. Click "Run workflow"
3. Check "Publish to PyPI" if you want to publish (otherwise just builds)
4. Wheels are built for Linux and Windows, then published via trusted publishing

### Manual publishing

```bash
# Build all wheels locally or download from CI artifacts
pip install twine
twine upload dist/*.whl dist/*.tar.gz
```

## How the Build Works

### cibuildwheel flow

1. **`before-all`** (runs once per container/VM):
   - Installs gfortran, cmake, make
   - Runs `cmake` + `make` to build the mystran binary
   - On Linux: uses `-static-libgfortran -static-libgcc` to avoid runtime deps
   - On Windows: uses `-static` to avoid DLL deps
   - Verifies the binary doesn't link libgfortran dynamically

2. **Wheel build** (runs per Python version):
   - `hatch_build.py` finds the pre-built binary in `upstream/Binaries/`
   - Copies it into `mystran/_data/bin/`
   - Sets the wheel tag to `py3-none-<platform>`

3. **`auditwheel repair`** (Linux only):
   - Re-tags the wheel to manylinux
   - Falls back to plain copy if repair fails

4. **Test** (runs per Python version):
   - Imports `mystran` and verifies `get_mystran_binary()` returns a valid path

### Key design decisions

- **Static linking**: libgfortran is statically linked to avoid the auditwheel
  corruption bug (auditwheel tries to patch ELF executables like shared libs,
  which corrupts them). With only libc/libm as dynamic deps, auditwheel just
  re-tags without patching.

- **`py3-none-<platform>` tag**: The wheel contains a standalone executable,
  not a CPython extension. Using `py3-none-*` means one wheel works for all
  Python 3.x versions on that platform.

- **git subtree** (not submodule): Subtrees are self-contained — cloning the
  repo gets everything without `--recursive`. Updates are a single command.

## Troubleshooting

### "cmake not found" in manylinux container

The `before-all` tries `yum install cmake3` (RHEL/CentOS) then falls back to
`apt-get install cmake` (Debian). If your manylinux image uses neither, you may
need to adjust.

### auditwheel corrupts the binary

This happens if the binary dynamically links libgfortran. Verify with:
```bash
ldd upstream/Binaries/mystran | grep libgfortran
```
If it shows libgfortran, the static linking flags aren't working. Check that
`libgfortran.a` is available in the build container.

### SuperLU submodule issues

If building locally, ensure submodules are initialized:
```bash
cd upstream && git submodule update --init --recursive
```
In cibuildwheel, `before-all` handles this. In GitHub Actions, `submodules: recursive` is set.
