# 为 OpenHarmony（OHOS）构建 Frida

[English](BUILDING-ohos.md) | [简体中文](BUILDING-ohos.zh-CN.md)

本分支面向 HarmonyOS / OpenHarmony 的模拟器镜像与真机。相对上游额外包含三处改动：

- **frida-core** — `spawn` 注入前先等待 musl TLS 就绪。当 ELF 解释器同时充当 C 库
  （`ld-musl-*.so.1`）时，这样可避免 `pthread_create()` 读取栈保护字而崩溃。
- **frida-gum** — 默认 JavaScript 运行时为 QuickJS，V8 默认关闭。
- **envsetup.sh** — 通过 `OHOS_ARCH` 选择目标架构。

## 前置条件

| 项目 | 说明 |
| --- | --- |
| Linux x86_64 构建机 | 在 Ubuntu 22.04 上验证；可为两种 OHOS 架构交叉编译。 |
| OpenHarmony Native SDK | 需要 `native/llvm`（clang 与 LLVM binutils）和 `native/sysroot`。请在 `envsetup.sh` 中把 `OHOS_SDK` 指向它。 |
| Node.js >= 18 | configure/build 阶段需要；系统自带的版本通常过旧。 |
| Python 3.8+ | 用于运行 `releng/` 内置的 Meson。 |
| 约 4 GB 空闲磁盘 + 网络 | 首次 configure 会向 `deps/` 下载约 1.3 GB 的预编译工具链与 SDK。 |
| 本仓库及子模块 fork 的访问权限 | 两个 fork 均为私有，无法匿名克隆。 |

## 分支

请使用 **`frida-hmos/17.2.11`**。默认分支（`main`）不包含本构建所需的
`envsetup.sh` 与子模块 pin。

## 1. 克隆

```sh
git clone -b frida-hmos/17.2.11 --recurse-submodules git@github.com:hx1997/frida-hmos.git
cd frida-hmos
```

如果之前克隆时漏了子模块，可事后补拉：

```sh
git submodule update --init --recursive
```

## 2. 选择目标架构与工具链

打开 `envsetup.sh`，把 `OHOS_SDK` 改成你的 SDK 路径，然后：

```sh
export OHOS_ARCH=x86_64     # 模拟器镜像用 x86_64，真机用 aarch64
source ./envsetup.sh
echo "$CC"                  # .../clang --target=x86_64-linux-ohos
```

`envsetup.sh` 会为所选架构导出 `CC`、`CXX`、`CFLAGS`、`CXXFLAGS`
（其中包含 `-D__MUSL__=1`）以及各 LLVM binutils。

## 3. 配置

```sh
export PATH=/path/to/node18/bin:$PATH

./configure --host=linux-x86_64-musl      # aarch64 用：--host=linux-arm64-musl
```

- 必须使用 **`-musl`** 主机名。`--host=linux-x86_64-ohos` 会失败，因为上游依赖服务器
  并没有 `sdk-linux-x86_64-ohos` 这个 bundle；改用 musl SDK 配合
  `envsetup.sh` 里的 OHOS clang，产出的仍是面向 OHOS 的二进制。
- 首次运行会把工具链与 SDK 下载到 `deps/`，之后再复用。
- 交叉文件（`build/frida-linux-<arch>-musl.txt`）会自动生成，无需手写。

## 4. 编译

```sh
ninja -C build subprojects/frida-core/server/frida-server
ninja -C build subprojects/frida-core/lib/gadget/frida-gadget.so
```

产物：

- `build/subprojects/frida-core/server/frida-server`
- `build/subprojects/frida-core/lib/gadget/frida-gadget.so`

快速自检：

```sh
file build/subprojects/frida-core/server/frida-server
# ELF 64-bit LSB pie executable, x86-64, dynamically linked,
# interpreter /lib/ld-musl-x86_64.so.1, stripped
```

## 5. JavaScript 运行时

默认运行时是 QuickJS：`subprojects/frida-gum/meson.options` 中把 `v8` 设为
`disabled`。

- 命令行显式指定 `--runtime qjs`，或在 API 中创建脚本时传 `runtime: 'qjs'`。
- 可以打开 V8，但当前 OHOS 构建尚不支持：

  ```sh
  ./releng/meson/meson.py configure build -Dfrida-gum:v8=enabled
  ```

  SDK bundle 里的 V8 是用 libstdc++ 编译的，而 OHOS 工具链链接的是 libc++，
  因此链接 agent 时会报 `std::__cxx11` / `std::__n1` 未定义符号。注意该选项是
  **子项目级** 的：写成 `-Dv8=...` 会被判为未知选项。

## 6. 在真机或模拟器上运行

```sh
hdc file send build/subprojects/frida-core/server/frida-server /data/local/tmp/frida-server
hdc shell "chmod 700 /data/local/tmp/frida-server"
hdc shell "/data/local/tmp/frida-server -l 127.0.0.1:27052"
```

模拟器通常需要端口转发：

```sh
hdc fport tcp:37052 tcp:27052
frida -H 127.0.0.1:37052 -f com.example.app --runtime qjs -l agent.js
```

## 故障排查

| 现象 | 原因 / 解决办法 |
| --- | --- |
| `Unable to download SDK: missing bundle at .../sdk-linux-x86_64-ohos.tar.xz` | 改用 `--host=linux-x86_64-musl`（或 `linux-arm64-musl`）。 |
| `Need Node.js >= 18.0.0 to process JavaScript code at build time` | 把 Node >= 18 放到 `PATH` 最前面。 |
| `ERROR: Unknown options: "v8"` | 该选项是子项目级的：用 `-Dfrida-gum:v8=disabled` / `=enabled`。 |
| 链接 agent 时报 `undefined symbol: std::__cxx11...` 或 `std::__n1...` | V8 被打开了；保持关闭。 |
| `git submodule failed to init` | 没有私有 fork 的访问权限，或未提供 HTTPS 凭据。 |
| `./envsetup.sh: No such file or directory` | 分支不对；请检出 `frida-hmos/17.2.11`。 |

## 本分支改动位置

- `subprojects/frida-core/src/linux/frida-helper-backend.vala` — spawn 阶段的
  TLS 等待（`InjectSession.wait_for_musl_tls`）。
- `subprojects/frida-gum/meson.options` — `v8` 默认值改为 `disabled`。
- `envsetup.sh` — 支持 `aarch64` / `x86_64` / `arm` 的架构选择。