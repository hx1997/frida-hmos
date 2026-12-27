#!/usr/bin/env python3
"""Rebuild the SDK libraries that depend on the OHOS libc or compiler ABI."""

import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from releng import deps
from releng.machine_spec import MachineSpec


def main():
    arch = {"aarch64": "arm64", "x86_64": "x86_64"}[os.environ["OHOS_ARCH"]]
    machine = MachineSpec.parse(f"linux-{arch}-musl")
    build_machine = MachineSpec.make_from_local_system()
    cache = deps.detect_cache_dir(ROOT)
    sdk = cache / f"sdk-{machine.identifier}"
    deps.ensure_sdk(machine, cache)

    builder = deps.Builder(deps.Bundle.SDK, build_machine, machine, False)
    # Reuse the toolchain shipped with this checkout, rather than the older
    # bootstrap toolchain used when building all dependencies from scratch.
    builder._params.bootstrap_version = builder._params.deps_version
    builder._prepare()
    machine = builder._host_machine

    prefix = builder._get_prefix(machine)
    shutil.copytree(sdk, prefix, dirs_exist_ok=True, symlinks=True)
    for pc in prefix.rglob("*.pc"):
        pc.write_text(pc.read_text().replace("${frida_sdk_prefix}", prefix.as_posix()))

    packages = ["glib", "glib-networking"]
    if arch == "arm64":
        # The generic SDK uses GCC outline atomics unavailable in OHOS Clang.
        packages += ["libffi", "usrsctp", "libbpf"]

    for name in packages:
        pkg = builder._resolve_package(builder._params.packages[name])
        builder._clone_repo_if_needed(pkg)
        source = builder._get_sourcedir(pkg)
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
        if revision != pkg.version:
            raise RuntimeError(f"{source}: expected {pkg.version}, found {revision}")

        if name == "glib-networking":
            configure_ohos_tls(source)

        if name == "libbpf":
            # libbpf's vendored Linux socket header omits the OHOS libc's
            # sockaddr_storage definition; keyctl's __user is an annotation.
            socket_header = Path(os.environ["OHOS_SDK"]) / "native/sysroot/usr/include/linux/socket.h"
            args = shlex.split(os.environ["CFLAGS"]) + ["-include", str(socket_header), "-D__user="]
            pkg.options.append(deps.OptionSpec("-Dc_args=" + repr(args)))

        print(f"Building {name} for {machine.identifier}", flush=True)
        try:
            builder._build_package_for_machine(pkg, machine)
        except subprocess.CalledProcessError as e:
            print(e.stdout or "", file=sys.stderr)
            print(e.stderr or "", file=sys.stderr)
            raise
        manifest = builder._get_manifest_path(pkg, machine)
        for entry in manifest.read_text().splitlines():
            source_file = prefix / entry
            dest = sdk / entry
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_file, dest, follow_symlinks=False)
            if dest.suffix == ".pc":
                dest.write_text(dest.read_text().replace(prefix.as_posix(), "${frida_sdk_prefix}"))
        shutil.copy2(manifest, sdk / "manifest" / manifest.name)

    print(f"OHOS SDK ready: {sdk}", flush=True)


def configure_ohos_tls(source):
    path = source / "tls/openssl/gtlsdatabase-openssl.c"
    text = path.read_text()
    original = "  ERR_clear_error ();\n  if (!X509_STORE_set_default_paths (store))"
    replacement = """#ifdef __OHOS__
  const gchar *ca_dir = g_getenv ("SSL_CERT_DIR");
  if (ca_dir == NULL)
    ca_dir = "/system/etc/security/certificates";
#endif

  ERR_clear_error ();
#ifdef __OHOS__
  if (!X509_STORE_load_locations (store, g_getenv ("SSL_CERT_FILE"), ca_dir))
#else
  if (!X509_STORE_set_default_paths (store))
#endif"""
    if replacement not in text:
        path.write_text(text.replace(original, replacement))


if __name__ == "__main__":
    main()
