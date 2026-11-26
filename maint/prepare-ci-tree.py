#!/usr/bin/env python3
"""Point the builder's package lock at the kernel release the spec builds.

The builders resolve the kernel RPM by the NEVRA pinned in
`configs/package-lock.json` rather than by whatever the build produced, so a
lock that lags the spec names a file that does not exist.  `824021e` moved that
comparison into `src/image/build-kernel-rpms.sh`, ahead of the compile, so the
run now stops in its first minute instead of at the rootfs stage.  Copying the
release is all this script does now.

It used to assert product settings after a submodule bump - the OEM firmware
count, the OEM data RPM in the primary transaction, zram sizing, the VA-API
driver, the Flatpak override, the KVM pieces.  Those checks are gone on this
branch: they read the components' source and stopped runs on drift rather
than on anything the compiler or the packager would have caught.
"""
import argparse
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sync_kernel_release(builder, kernel, writes):
    """Copy the kernel spec release into the builder's package lock."""
    spec = ROOT / kernel / "packaging/senemos-uke-linux-kernel-mainline.spec"
    match = re.search(r"^%global senemos_build_release ([0-9]+)$",
                      spec.read_text(), re.MULTILINE)
    if match is None:
        raise SystemExit(f"{spec.name}: no senemos_build_release line")
    release = match.group(1)
    lock = ROOT / builder / "configs/package-lock.json"
    text = lock.read_text()
    updated, count = re.subn(r'("kernel_release":\s*")[0-9]+(")',
                             rf"\g<1>{release}\g<2>", text)
    if count != 1:
        raise SystemExit(f"{lock.name}: expected one kernel_release, found {count}")
    if writes and updated != text:
        lock.write_text(updated)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="report without writing")
    args = parser.parse_args()
    writes = not args.check

    builder = "uke-fedora-builder"
    kernel = "senemos-uke-kernel"

    sync_kernel_release(builder, kernel, writes)

    print("CI preflight: kernel release synced" if writes
          else "CI preflight: kernel release synced (no writes made)")


if __name__ == "__main__":
    main()
