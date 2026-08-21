# CableMancer

**把桌后那根线也变成可版本化的基础设施。**

[English](README.md) · [配置格式](docs/configuration.md) ·
[故障与修复](docs/troubleshooting.md) · [差异化调研](docs/research.md)

USB-C 桌面看起来接对了，并不代表供电、显示和数据都能穿过每一个线缆、
扩展坞内部路径和转接环节。CableMancer 读取一个声明式连接图，为每项需求
寻找容量最大的可行路径，并直接指出瓶颈或缺失证据。

它是离线、零运行时第三方依赖的真实分析器，不是兼容性清单或只有界面的空壳；
它不会探测硬件，也不会访问网络。

## 30 秒运行

```console
python -m pip install .
cablemancer demo --output-dir cablemancer-demo
cablemancer analyze cablemancer-demo/setup.json
```

内置样例会验证三条独立路径：65 W 笔记本供电、4K 显示链路和 10 Gbps
外置 SSD 数据链路。完整通过时退出码为 `0`。

再运行一个“配置合法、能力不足”的样例：

```console
cablemancer analyze examples/power-bottleneck.json
```

```text
Status: FAIL (0/1 requirements passed)
Required: 65 w | Delivered: 45 w
Code: CAPACITY_SHORTFALL
Limiting links: charging-cable
```

此时退出码为 `2`，报告仍完整保留；JSON 输出可直接用于 CI：

```console
cablemancer analyze examples/one-cable-desk.json --format json
cablemancer analyze examples/one-cable-desk.json \
  --format markdown --output report.md --diagram topology.mmd
```

## 能做什么

- 把线缆、端口、转接器和扩展坞内部通路建模为有向连接；
- 分别分析 power、data 和 display；
- 要求每段路径的单位和 feature token 与需求严格匹配；
- 选择“最窄环节容量最大”的可行路径并定位瓶颈；
- 区分无路径、单位不匹配、缺少特性和容量不足；
- 生成确定性的 text、JSON、Markdown 和 Mermaid 证据。

退出码固定为：`0` 表示输入合法且全部通过，`1` 表示配置或 I/O 错误，
`2` 表示分析完成但至少一项需求失败。

## PASS 的边界

PASS 只说明“用户声明的能力证据在逻辑上足以满足该需求”。它不代表电气质量、
真实设备协商、USB-IF 认证、安全保证或实机兼容。CableMancer 也不会看到
“USB4”就自行补出带宽、供电或显示能力；数值与特性必须在配置里显式声明。

v0.1 会独立分析每项需求，不计算并发链路共享的总功率或总带宽。

## 样例与验收

- [完整桌面](examples/one-cable-desk.json)
- [供电瓶颈](examples/power-bottleneck.json)
- [显示特性缺口](examples/display-feature-gap.json)
- [非法端口引用](examples/invalid-unknown-port.json)

```console
python -m unittest discover -s tests -v
python scripts/verify.py
```

一键验收会覆盖测试、编译、确定性输出、wheel 构建、包内容以及全新虚拟环境中
安装后的 CLI 冒烟。具体失败修复见 [docs/troubleshooting.md](docs/troubleshooting.md)。

项目采用 [MIT License](LICENSE)。
