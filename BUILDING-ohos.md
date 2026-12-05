# Building Frida for OpenHarmony (OHOS)

[English](BUILDING-ohos.md) | [简体中文](BUILDING-ohos.zh-CN.md)

This fork targets HarmonyOS / OpenHarmony emulator images and devices. On top of
upstream it carries three changes:

- **frida-core** — waits for musl TLS before injecting on `spawn`, so
  `pthread_create()` no longer faults on the stack-guard read when the ELF
  interpreter is also the C library (`ld-musl-*.so.1`).
- **frida-gum** — QuickJS is the default JavaScript runtime; V8 is disabled.
- **envsetup.sh** — `OHOS_ARCH` selects the target architecture.

## Prerequisites

| Requirement | Notes |
| --- | --- |
| Linux x86_64 build host | Tested on Ubuntu 22.04; cross-compiles for both OHOS architectures. |
| OpenHarmony Native SDK | Needs `native/llvm` (clang + LLVM binutils) and `native/sysroot`. Point `OHOS_SDK` at it in `envsetup.sh`. |
| Node.js >= 18 | Required at configure/build time; the system default is often too old. |
| Python 3.8+ | Runs the bundled Meson from `releng/`. |
| ~4 GB free disk + network | `deps/` receives roughly 1.3 GB of prebuilt toolchain and SDK bundles on first configure. |
| Access to this repository and its submodule forks | Both forks are private; anonymous cloning is not possible. |

## Branch

Use **`frida-hmos/17.2.11`**. The default branch (`main`) does not contain
`envsetup.sh` or the submodule pins this build depends on.

## 1. Clone

```sh
git clone -b frida-hmos/17.2.11 --recurse-submodules git@github.com:hx1997/frida-hmos.git
cd frida-hmos
```

Cloned without submodules? Fetch them afterwards:

```sh
git submodule update --init --recursive
```

## 2. Select the target architecture and toolchain

Open `envsetup.sh` and set `OHOS_SDK` to your SDK installation, then:

```sh
export OHOS_ARCH=x86_64     # x86_64 for emulator images, aarch64 for devices
source ./envsetup.sh
echo "$CC"                  # .../clang --target=x86_64-linux-ohos
```

`envsetup.sh` exports `CC`, `CXX`, `CFLAGS`, `CXXFLAGS` (including `-D__MUSL__=1`)
and the LLVM binutils for the selected architecture.

## 3. Configure

```sh
export PATH=/path/to/node18/bin:$PATH

./configure --host=linux-x86_64-musl      # aarch64: --host=linux-arm64-musl
```

- Use the **`-musl` host**. `--host=linux-x86_64-ohos` fails because upstream's
  dependency server has no `sdk-linux-x86_64-ohos` bundle; the musl SDK combined
  with the OHOS clang from `envsetup.sh` produces OHOS-targeted binaries.
- The first run downloads the toolchain and SDK into `deps/` and reuses them
  afterwards.
- The cross file (`build/frida-linux-<arch>-musl.txt`) is generated
  automatically — no hand-written cross file is needed.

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

- Select it explicitly on the CLI with `--runtime qjs`, or `runtime: 'qjs'` when
  creating a script through the API.
- V8 can be enabled, but OHOS builds are not supported with it yet:

  ```sh
  ./releng/meson/meson.py configure build -Dfrida-gum:v8=enabled
  ```

  The V8 archive in the SDK bundle is built against libstdc++, while the OHOS
  toolchain links libc++, so linking the agent fails with undefined
  `std::__cxx11` / `std::__n1` symbols. Note the option is **subproject-scoped**;
  `-Dv8=...` is rejected as an unknown option.

## 6. Run on a device or emulator

```sh
hdc file send build/subprojects/frida-core/server/frida-server /data/local/tmp/frida-server
hdc shell "chmod 700 /data/local/tmp/frida-server"
hdc shell "/data/local/tmp/frida-server -l 127.0.0.1:27052"
```

Emulators are usually reached through port forwarding:

```sh
hdc fport tcp:37052 tcp:27052
frida -H 127.0.0.1:37052 -f com.example.app --runtime qjs -l agent.js
```

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `Unable to download SDK: missing bundle at .../sdk-linux-x86_64-ohos.tar.xz` | Use `--host=linux-x86_64-musl` (or `linux-arm64-musl`). |
| `Need Node.js >= 18.0.0 to process JavaScript code at build time` | Put a Node >= 18 first in `PATH`. |
| `ERROR: Unknown options: "v8"` | The option is subproject-scoped: `-Dfrida-gum:v8=disabled` / `=enabled`. |
| `undefined symbol: std::__cxx11...` or `std::__n1...` at agent link | V8 is enabled; keep it disabled. |
| `git submodule failed to init` | No access to the private forks, or HTTPS credentials were not provided. |
| `./envsetup.sh: No such file or directory` | Wrong branch; check out `frida-hmos/17.2.11`. |

## Where the fork's changes live

- `subprojects/frida-core/src/linux/frida-helper-backend.vala` — the spawn-time
  TLS wait (`InjectSession.wait_for_musl_tls`).
- `subprojects/frida-gum/meson.options` — `v8` defaults to `disabled`.
- `envsetup.sh` — `OHOS_ARCH` selection for `aarch64` / `x86_64` / `arm`.