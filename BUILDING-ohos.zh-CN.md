# 为 HarmonyOS 构建 Frida（OpenHarmony SDK）

[English](BUILDING-ohos.md) | [简体中文](BUILDING-ohos.zh-CN.md)

本分支面向 HarmonyOS / OpenHarmony 的模拟器镜像与真机。

## 前置条件

| 项目 | 说明 |
| --- | --- |
| Linux x86_64 构建机 | 在 Ubuntu 22.04 上验证；可为两种 OHOS 架构交叉编译。 |
| OpenHarmony Native SDK | `OHOS_SDK` 指向 SDK 根目录即可，例如 `/path/to/sdk/default/openharmony`。 |
| Node.js >= 18 | configure/build 阶段需要；系统自带的版本通常过旧。 |
| Python 3.8+ | 用于运行 `releng/` 内置的 Meson。 |
| 约 4 GB 空闲磁盘 + 网络 | 首次 configure 会向 `deps/` 下载约 1.3 GB 的预编译工具链与 SDK。 |

## 分支

本分支 **`frida-hmos/17.32.2`** 同步上游 17.32.2；原 `frida-hmos/17.2.11` 分支保留。

`deps/` 不被 Git 跟踪，且依赖版本由当前分支的 `releng` 子模块锁定，不会随
`git switch` 一起切换。`frida-hmos/17.32.2` 使用 `20261222` 依赖（ngtcp2 1.26，
`libngtcp2_crypto_ossl`），`frida-hmos/17.2.11` 使用 `20250919` 依赖（ngtcp2
1.0.90，`libngtcp2_crypto_quictls`）。

切换分支后不要复用旧 `deps/`：先更新子模块，再删除旧 `deps/`（最稳妥是直接
`rm -rf deps`；至少要删除不匹配的 `deps/sdk-linux-*`、`deps/toolchain-linux-x86_64`
以及本地缓存的 `deps/sdk-*.tar.xz` / `deps/toolchain-*.tar.xz`），然后按第 3 节
重新执行 `tools/build-ohos-sdk.py` 和 `./configure`。否则 configure 可能报告缺少
`libngtcp2_crypto_quictls` / `libngtcp2_crypto_ossl`，或 Meson 报
`Tried to override dependency 'libngtcp2'`。

## 1. 克隆

```sh
git clone --branch frida-hmos/17.32.2 https://github.com/hx1997/frida-hmos.git
cd frida-hmos
```

构建所需的三个子模块（`releng`、`frida-gum`、`frida-core`）会由 `configure`
自动拉取，无需手动初始化。

## 2. 选择目标架构与工具链

设置 SDK 路径与目标架构，然后加载环境：

```sh
export OHOS_ARCH=x86_64      # 模拟器镜像用 x86_64，真机用 aarch64
export OHOS_SDK=/path/to/sdk/default/openharmony
source ./envsetup.sh
echo "$CC"                   # .../clang --target=x86_64-linux-ohos
```

`OHOS_SDK` 必须包含 `native/llvm`，否则 `envsetup.sh` 会直接报错退出。
它会为所选架构导出 `CC`、`CXX`、`CFLAGS`、`CXXFLAGS`（其中包含 `-D__MUSL__=1` 与
`-funwind-tables`）以及各 LLVM binutils。

## 3. 配置

```sh
export PATH=/path/to/node18/bin:$PATH
python3 tools/ensure-submodules.py
python3 tools/build-ohos-sdk.py

./configure --host=linux-x86_64-musl      # aarch64 用：--host=linux-arm64-musl
```

`build-ohos-sdk.py` 使用当前分支锁定的依赖版本和 OHOS 工具链重建 GLib 与
glib-networking（并打补丁使其从 `/system/etc/security/certificates` 加载系统 CA
证书）；arm64 还会重建 libffi、usrsctp、libbpf，以匹配 OHOS 的 libc 和原子操作
ABI。每个架构首次构建、SDK 或依赖版本变化后运行一次。

- 首次运行会把工具链与 SDK 下载到 `deps/`，之后再复用。
- 交叉文件（`build/frida-linux-<arch>-musl.txt`）会自动生成，无需手写。

仓库内的 [`tools/hmos-version.py`](tools/hmos-version.py) 根据最近的稳定版标签和
提交距离计算版本号，忽略 `-dev.*` 标签；配置时会自动调用。需要保留完整 Git 历史，
已有浅克隆请先执行 `git fetch --unshallow --tags`。

更新源码后，用 [`hmos-configure.sh`](hmos-configure.sh) 刷新已有构建目录：

```sh
python3 tools/hmos-version.py  # 查看当前版本号
./hmos-configure.sh build     # 重新配置上面使用的构建目录
```

刷新两个架构目录可执行 `./hmos-configure.sh build-arm64 build-x86`；
不传目录参数时也默认使用这两个目录。脚本不执行编译，之后仍需运行下面的 Ninja 命令。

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

- 可以打开 V8，但当前 OHOS 构建尚不支持：

  ```sh
  ./releng/meson/meson.py configure build -Dfrida-gum:v8=enabled
  ```

  SDK bundle 里的 V8 是用 libstdc++ 编译的，而 OHOS 工具链链接的是 libc++，
  因此链接 agent 时会报 `std::__cxx11` / `std::__n1` 未定义符号。注意该选项是
  **子项目级** 的：写成 `-Dv8=...` 会被判为未知选项。

## 6. 在真机或模拟器上运行

### 6.1 frida-server（需要 root）

推送 server：

```sh
hdc file send build/subprojects/frida-core/server/frida-server /data/local/tmp/frida-server
hdc shell "chmod 700 /data/local/tmp/frida-server"
```

用 spawn 模式启动 App 需要关掉应用池，重启后生效：

```sh
hdc shell param set persist.sys.prefork.enable false
hdc shell reboot
```

较新的镜像（OHOS 7.0 及以上）上，appspawn 在 fork 子进程前会预加载一批动态库，
导致子进程里多出一份链接器的整文件映射。bootstrapper 可能把它当成真正的 `libc`，
从而以 `libc-unsupported` 失败。spawn 之前先关掉该预加载（重启 appspawn 后生效）：

```sh
hdc shell param set persist.appspawn.preload false
hdc shell "kill -9 $(pidof appspawn)"
```

需要恢复默认行为时：

```sh
hdc shell param set persist.appspawn.preload true
hdc shell "kill -9 $(pidof appspawn)"
```

重启后启动 server、转发端口，再 spawn 应用：

```sh
hdc shell "/data/local/tmp/frida-server -l 127.0.0.1:27052"
hdc fport tcp:37052 tcp:27052
frida -H 127.0.0.1:37052 -f com.example.app -l agent.js
```

### 6.2 frida-gadget

让 App 加载 gadget，例如把 `frida-gadget.so` 重打包进它的 HAP（或由 App 自行
`dlopen()`）。加载后 gadget 监听 `127.0.0.1:27042`：

```sh
hdc fport tcp:37042 tcp:27042
frida -H 127.0.0.1:37042 -l agent.js
```

## 故障排查

| 现象 | 原因 / 解决办法 |
| --- | --- |
| `envsetup: OHOS_SDK does not point at an OpenHarmony Native SDK` | 把 `OHOS_SDK` 指向包含 `native/llvm` 的 SDK 根目录。 |
| `Need Node.js >= 18.0.0 to process JavaScript code at build time` | 把 Node >= 18 放到 `PATH` 最前面。 |
| configure 期间报 `Compressed file ended before the end-of-stream marker was reached` | 依赖下载被中断：删掉 `deps/_*` 后重新执行 `./configure`。 |
| configure 报缺少 `libngtcp2_crypto_quictls` / `libngtcp2_crypto_ossl`，或 Meson 报 `Tried to override dependency 'libngtcp2'` | `deps/` 来自另一个分支，或残留了不匹配的本地 `deps/sdk-*.tar.xz`。切换分支后删除旧 `deps/`，按第 3 节重新执行 `tools/build-ohos-sdk.py` 和 `./configure`。 |
| `ERROR: Unknown options: "v8"` | 该选项是子项目级的：用 `-Dfrida-gum:v8=disabled` / `=enabled`。 |
| 链接 agent 时报 `undefined symbol: std::__cxx11...` 或 `std::__n1...` | V8 被打开了；保持关闭。 |
| `./envsetup.sh: No such file or directory` | 分支不对；请检出 `frida-hmos/17.32.2`。 |
| 注入 `appspawn` 时报 `bootstrapper failed due to 'libc-unsupported'` | 之前的注入在 `appspawn` 里残留了 `frida-agent-*.so` 的 memfd 映射，导致 libc 探测失败。重启设备（`hdc shell reboot`）后再注入 `appspawn`。 |

## 已知问题

| 现象 | 原因 / 解决办法 |
| --- | --- |
| spawn 报成功、脚本也能跑，但应用进程随即退出（`exit with code:0`、`AppMS: Kill Reason:app exit` 且 `FOREGROUND=0`；OHOS 7.0 上还会出现 `SCBSPVM: onTerminateScene ... isSessionException=true`） | 设备处于锁屏状态。锁屏时启动 UIAbility 会被系统判定为非法场景并立即回收。spawn 前先解锁，例如 `hdc shell uitest uiInput swipe 600 2200 600 600 300`，或手动解锁。模拟器刚启动完成时仍处于锁屏（即使看起来已就绪），开机后先解锁一次；解锁后重试 spawn 即可成功。 |
| `frida -F` 报 `Unable to get frontmost application: not implemented`，`frida-ps -a` 输出 `No running applications.` | Linux host 的前台应用/应用列表查询只对 Android 实现：通用路径直接返回 `FRIDA_ERROR_NOT_SUPPORTED`（`src/linux/system-linux.c`），`enumerate_applications()` 返回空列表（`src/linux/hmos-host-session.vala`）。请改为指定应用：`frida -p $(pidof <bundle>)` 或 `frida -f <bundle>`；`frida-ps` 进程列表可正常使用。 |
