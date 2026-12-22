# Frida for HarmonyOS

**简体中文** · [English](README.en.md)

[![Release](https://img.shields.io/github/v/release/hx1997/frida-hmos)](https://github.com/hx1997/frida-hmos/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/hx1997/frida-hmos/total)](https://github.com/hx1997/frida-hmos/releases)
[![GitHub Stars](https://img.shields.io/github/stars/hx1997/frida-hmos)](https://github.com/hx1997/frida-hmos/stargazers)

frida-hmos 将 [Frida](https://frida.re/) 移植到 HarmonyOS，提供 `frida-server` 和 `frida-gadget` 两种运行方式。开发机上可以继续使用 Frida CLI 和 Python 绑定。

[下载预编译版本](https://github.com/hx1997/frida-hmos/releases/latest) · [从源码构建](BUILDING-ohos.zh-CN.md) · [ArkTS Bridge](https://github.com/hx1997/frida-arkts-bridge)

## 选择运行方式

| 环境 | 组件 | 文件 |
| --- | --- | --- |
| 有 root 权限的设备或模拟器 | frida-server | `frida-server-<版本>-hmos-<架构>` |
| 可重新构建的应用 | Frida Gadget | `frida-gadget-<版本>-hmos-<架构>.so` |

下载时按设备或模拟器的 CPU 架构选择 `arm64` 或 `x86_64`。Gadget 随应用一起打包，可以在非 root 真机上调试。

## 调试 ArkTS

[frida-arkts-bridge](https://github.com/hx1997/frida-arkts-bridge) 是配套的纯 JavaScript 桥接库。用它可以 hook ArkTS 方法和构造函数、调用原实现并恢复，也可以枚举模块和导出、构造对象、调用方法和查看调用栈。它支持 ArkTS 与 Frida 之间的 Promise 双向转换。

## 相关项目

本项目基于 [Frida](https://github.com/frida/frida)，平台适配还涉及 [frida-core-hmos](https://github.com/hx1997/frida-core-hmos) 和 [frida-gum-hmos](https://github.com/hx1997/frida-gum-hmos)。

[Frida 官方文档](https://frida.re/docs/home/) · [许可证](COPYING)
