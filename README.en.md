# Frida for HarmonyOS

[简体中文](README.md) · **English**

[![Release](https://img.shields.io/github/v/release/hx1997/frida-hmos)](https://github.com/hx1997/frida-hmos/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/hx1997/frida-hmos/total)](https://github.com/hx1997/frida-hmos/releases)
[![GitHub Stars](https://img.shields.io/github/stars/hx1997/frida-hmos)](https://github.com/hx1997/frida-hmos/stargazers)

frida-hmos brings [Frida](https://frida.re/) to HarmonyOS. It provides `frida-server` and `frida-gadget` and works with the Frida CLI and Python bindings on your development machine.

[Download binaries](https://github.com/hx1997/frida-hmos/releases/latest) · [Build from source](BUILDING-ohos.md) · [ArkTS Bridge](https://github.com/hx1997/frida-arkts-bridge)

## Choose a component

| Environment | Component | File |
| --- | --- | --- |
| Rooted device or emulator | frida-server | `frida-server-<version>-hmos-<arch>` |
| App you can rebuild | Frida Gadget | `frida-gadget-<version>-hmos-<arch>.so` |

Choose `arm64` or `x86_64` to match the device or emulator. You can bundle Gadget with your app to debug it on a non-rooted phone.

## Debugging ArkTS

[frida-arkts-bridge](https://github.com/hx1997/frida-arkts-bridge) is a companion library written in JavaScript. You can hook ArkTS methods and constructors, call the original implementation and restore it. You can also list modules and exports, construct objects, call methods and inspect stack traces. It also converts promises in both directions.

## Related projects

This port builds on [Frida](https://github.com/frida/frida). Platform-specific changes also live in [frida-core-hmos](https://github.com/hx1997/frida-core-hmos) and [frida-gum-hmos](https://github.com/hx1997/frida-gum-hmos).

[Frida documentation](https://frida.re/docs/home/) · [License](COPYING)
