# Building Frida for HarmonyOS (OpenHarmony SDK)

[English](BUILDING-ohos.md) | [简体中文](BUILDING-ohos.zh-CN.md)

This branch targets HarmonyOS / OpenHarmony emulator images and devices.

## Prerequisites

| Requirement | Notes |
| --- | --- |
| Linux x86_64 build host | Tested on Ubuntu 22.04; cross-compiles for both OHOS architectures. |
| OpenHarmony Native SDK | `OHOS_SDK` should point at the SDK root, e.g. `/path/to/sdk/default/openharmony`. |
| Node.js >= 18 | Required at configure/build time; the system default is often too old. |
| Python 3.8+ | Runs the bundled Meson from `releng/`. |
| ~4 GB free disk + network | `deps/` receives roughly 1.3 GB of prebuilt toolchain and SDK bundles on first configure. |

## Branch

This **`frida-hmos/17.32.2`** branch tracks upstream 17.32.2. The original
`frida-hmos/17.2.11` branch is retained.

`deps/` is untracked and its dependency version is pinned by the current
branch's `releng` submodule, so it does not change when you run `git switch`.
`frida-hmos/17.32.2` uses the `20261222` dependency set (ngtcp2 1.26,
`libngtcp2_crypto_ossl`), while `frida-hmos/17.2.11` uses `20250919`
(ngtcp2 1.0.90, `libngtcp2_crypto_quictls`).

Do not reuse a `deps/` tree from another branch: update the submodules, then
remove the stale `deps/` contents (safest is `rm -rf deps`; at minimum remove
the mismatched `deps/sdk-linux-*` and `deps/toolchain-linux-x86_64` directories
plus locally cached `deps/sdk-*.tar.xz` / `deps/toolchain-*.tar.xz` archives),
and re-run `tools/build-ohos-sdk.py` and `./configure` from section 3.
Otherwise configure may report missing `libngtcp2_crypto_quictls` /
`libngtcp2_crypto_ossl`, or Meson may fail with `Tried to override dependency
'libngtcp2'`.

## 1. Clone

```sh
git clone --branch frida-hmos/17.32.2 https://github.com/hx1997/frida-hmos.git
cd frida-hmos
```

The three submodules needed for the build (`releng`, `frida-gum`, `frida-core`)
are fetched automatically by `configure`; there is no need to initialise them
by hand.

## 2. Select the target architecture and toolchain

Set the SDK location and the target architecture, then source the environment:

```sh
export OHOS_ARCH=x86_64      # x86_64 for emulator images, aarch64 for devices
export OHOS_SDK=/path/to/sdk/default/openharmony
source ./envsetup.sh
echo "$CC"                   # .../clang --target=x86_64-linux-ohos
```

`OHOS_SDK` must contain `native/llvm`; `envsetup.sh` stops with a clear message
otherwise. It exports `CC`, `CXX`, `CFLAGS`, `CXXFLAGS` (including `-D__MUSL__=1` and
`-funwind-tables`) and the LLVM binutils for the selected architecture.

## 3. Configure

```sh
export PATH=/path/to/node18/bin:$PATH
python3 tools/ensure-submodules.py
python3 tools/build-ohos-sdk.py

./configure --host=linux-x86_64-musl      # aarch64: --host=linux-arm64-musl
```

`build-ohos-sdk.py` rebuilds GLib and glib-networking (patched to load CA
certificates from `/system/etc/security/certificates`) from the pinned
dependency revisions with the OHOS toolchain. On arm64 it also rebuilds libffi,
usrsctp, and libbpf to match the OHOS libc and atomic ABI. Run it once per
architecture, and again after changing the SDK or dependency version.

- The first run downloads the toolchain and SDK into `deps/` and reuses them
  afterwards.
- The cross file (`build/frida-linux-<arch>-musl.txt`) is generated
  automatically — no hand-written cross file is needed.

The repository's [`tools/hmos-version.py`](tools/hmos-version.py) calculates the
version from the nearest stable tag and its commit distance, ignoring `-dev.*`
tags. Configuration uses it automatically. Keep the full Git history; for an
existing shallow clone, run `git fetch --unshallow --tags` first.

After updating the source, refresh an existing build directory with
[`hmos-configure.sh`](hmos-configure.sh):

```sh
python3 tools/hmos-version.py  # print the current version
./hmos-configure.sh build     # reconfigure the directory used above
```

To refresh both architecture directories, run
`./hmos-configure.sh build-arm64 build-x86`; these are also the defaults when
no directory arguments are supplied. The script does not compile binaries;
continue with the Ninja commands below.

## 4. Build

```sh
ninja -C build subprojects/frida-core/server/frida-server
ninja -C build subprojects/frida-core/lib/gadget/frida-gadget.so
```

Outputs:

- `build/subprojects/frida-core/server/frida-server`
- `build/subprojects/frida-core/lib/gadget/frida-gadget.so`

Sanity check:

```sh
file build/subprojects/frida-core/server/frida-server
# ELF 64-bit LSB pie executable, x86-64, dynamically linked,
# interpreter /lib/ld-musl-x86_64.so.1, stripped
```

## 5. JavaScript runtime

QuickJS is the default: `subprojects/frida-gum/meson.options` sets `v8` to
`disabled`.

- V8 can be enabled, but OHOS builds are not supported with it yet:

  ```sh
  ./releng/meson/meson.py configure build -Dfrida-gum:v8=enabled
  ```

  The V8 archive in the SDK bundle is built against libstdc++, while the OHOS
  toolchain links libc++, so linking the agent fails with undefined
  `std::__cxx11` / `std::__n1` symbols. Note the option is **subproject-scoped**;
  `-Dv8=...` is rejected as an unknown option.

## 6. Run on a device or emulator

### 6.1 frida-server (root required)

Deploy the server:

```sh
hdc file send build/subprojects/frida-core/server/frida-server /data/local/tmp/frida-server
hdc shell "chmod 700 /data/local/tmp/frida-server"
```

Launching an app in spawn mode requires the app pool to be disabled, and a
reboot for it to take effect:

```sh
hdc shell param set persist.sys.prefork.enable false
hdc shell reboot
```

On newer images (OHOS 7.0 and later), appspawn preloads shared libraries
before forking a child. That leaves an extra whole-file mapping of the linker in
the child, which the bootstrapper can mistake for the real `libc` and abort with
`libc-unsupported`. Turn the preload off before spawning; appspawn picks the
parameter up when it is restarted:

```sh
hdc shell param set persist.appspawn.preload false
hdc shell "kill -9 $(pidof appspawn)"
```

To restore the default behaviour afterwards:

```sh
hdc shell param set persist.appspawn.preload true
hdc shell "kill -9 $(pidof appspawn)"
```

After the reboot, start the server, forward the port, and spawn the app:

```sh
hdc shell "/data/local/tmp/frida-server -l 127.0.0.1:27052"
hdc fport tcp:37052 tcp:27052
frida -H 127.0.0.1:37052 -f com.example.app -l agent.js
```

### 6.2 frida-gadget

Make the app load the gadget, for example by repackaging its HAP with
`frida-gadget.so` (or having the app `dlopen()` it). Once loaded, the gadget
listens on `127.0.0.1:27042`:

```sh
hdc fport tcp:37042 tcp:27042
frida -H 127.0.0.1:37042 -l agent.js
```

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `envsetup: OHOS_SDK does not point at an OpenHarmony Native SDK` | Point `OHOS_SDK` at the SDK root that contains `native/llvm`. |
| `Need Node.js >= 18.0.0 to process JavaScript code at build time` | Put a Node >= 18 first in `PATH`. |
| `Compressed file ended before the end-of-stream marker was reached` during configure | Interrupted dependency download: remove `deps/_*` and re-run `./configure`. |
| configure reports missing `libngtcp2_crypto_quictls` / `libngtcp2_crypto_ossl`, or Meson fails with `Tried to override dependency 'libngtcp2'` | `deps/` comes from another branch, or a mismatched local `deps/sdk-*.tar.xz` is present. After switching branches, remove the old `deps/` contents and re-run `tools/build-ohos-sdk.py` and `./configure` from section 3. |
| `ERROR: Unknown options: "v8"` | The option is subproject-scoped: `-Dfrida-gum:v8=disabled` / `=enabled`. |
| `undefined symbol: std::__cxx11...` or `std::__n1...` at agent link | V8 is enabled; keep it disabled. |
| `./envsetup.sh: No such file or directory` | Wrong branch; check out `frida-hmos/17.32.2`. |
| `bootstrapper failed due to 'libc-unsupported'; please file a bug` when attaching to `appspawn` | A previous injection left a `frida-agent-*.so` memfd mapping in `appspawn`, so libc detection fails. Reboot the device (`hdc shell reboot`) before injecting into `appspawn` again. |

## Known issues

| Symptom | Cause / workaround |
| --- | --- |
| Spawn reports success and the agent runs, but the app process exits right after (`exit with code:0`, `AppMS: Kill Reason:app exit` with `FOREGROUND=0`; on OHOS 7.0 `SCBSPVM: onTerminateScene ... isSessionException=true` also appears) | The device is locked. Starting a UIAbility while the lock screen is up makes the system tear the scene down again. Unlock before spawning, e.g. `hdc shell uitest uiInput swipe 600 2200 600 600 300`, or unlock by hand. A just-booted emulator is locked even when it looks ready, so unlock it once after boot; retrying the spawn after unlocking succeeds. |
| `frida -F` fails with `Unable to get frontmost application: not implemented`, and `frida-ps -a` prints `No running applications.` | Frontmost/application lookup is Android-only in the Linux host: the generic path returns `FRIDA_ERROR_NOT_SUPPORTED` (`src/linux/system-linux.c`) and `enumerate_applications()` returns an empty list (`src/linux/hmos-host-session.vala`). Attach to or spawn a specific app instead: `frida -p $(pidof <bundle>)` or `frida -f <bundle>`. Plain process listing (`frida-ps`) works. |
