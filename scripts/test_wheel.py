"""Quick smoke test for the installed mystran wheel."""
import mystran

exe = mystran.get_mystran_binary()
assert exe is not None, "bundled binary missing"
assert exe.exists(), f"binary path {exe} does not exist"
print(f"mystran installed - binary at {exe}")
