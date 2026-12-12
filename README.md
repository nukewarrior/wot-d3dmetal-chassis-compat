# WoT D3DMetal Chassis Compatibility

**《坦克世界》macOS / CrossOver / D3DMetal 底盘轮组兼容性修复**

本项目记录并指导修复《坦克世界》在 macOS CrossOver 的 D3DMetal 图形后端下，底盘负重轮骨骼蒙皮异常的问题。

典型表现：近距离观察移动中的坦克时，一排负重轮脱离底盘，围绕同一个错误支点旋转；改变观察距离后，异常可能消失。

> **这是一个面向 AI 编程代理的修复指南和可复现工作流，不是通用二进制补丁。**
>
> 用户可以把本仓库地址交给 Codex 或其他具备本地文件访问能力的 AI，让 AI 检查用户自己的客户端资源，并为该客户端生成适配的 `.wotmod`。本仓库不分发游戏资源，也不承诺一个补丁适用于所有服务器或版本。

[English](#english) · [可直接复制的中英文提示词](AI_PROMPT.md)

## 快速开始：把仓库交给 AI

把下面的仓库地址和提示词交给 Codex 等 AI：

```text
https://github.com/nukewarrior/wot-d3dmetal-chassis-compat

请先完整阅读这个仓库的 README.md、AGENTS.md、AI_PROMPT.md 和 docs/。
然后检查我本机安装的《坦克世界》客户端，确认服务器、客户端版本和底盘资源布局。
按照仓库记录的 D3DMetal BLENDWEIGHT 通道错位问题，先验证当前客户端是否存在相同问题，再制定并执行安全的本地修复方案，最终生成适配我当前客户端的 .wotmod。
不要直接套用其他服务器或版本的补丁；不要修改原始游戏文件；不要上传或提交游戏资源。
```

AI 必须能够访问本机游戏文件并运行必要的分析/构建命令。仅能阅读网页的聊天模式无法直接扫描本地客户端；这种情况下，AI 应先说明需要用户提供哪些非版权敏感的元数据或小型样本，而不是假装已经完成分析。

仓库提供[清单式构建工具](tools/README.md)：本地 AI 先核实资源及顶点布局、生成清单，工具再验证并打包。工具已通过合成数据测试，未在真实客户端实测，不会自动识别游戏资源。

## 已验证的技术基准

| 项目 | 已验证环境 |
|---|---|
| 设备 | Apple M5 |
| macOS | 27.2.1 (26B131) |
| CrossOver | Preview 20261211 |
| 图形后端 | D3DMetal 4.0b4 |
| 图形接口 | D3D11 / Feature Level 11_0 |
| 游戏客户端 | 坦克世界国服 2.4.2.1，build 1013 |
| 已扫描资源 | 6,761 个底盘资源 |
| 参考补丁 | `local.d3dmetal_chassis_weights_1.0.0.wotmod` |
| 参考补丁大小 | 约 2.4 GB |

### 已确认的故障机制

在上述环境的 GPU 抓帧和 Metal 中间代码中，观察到：

- 顶点步长为 40 字节。
- `BLENDINDICES` 位于字节偏移 24，通道映射为 `(2, 1, 0)`。
- `BLENDWEIGHT` 位于字节偏移 28，D3DMetal 生成的读取映射为 `(0, 1)`，而该资源的预期读取映射为 `(2, 1)`。
- 对示例权重字节 `00 00 FF 00`，错误读取得到 `(0, 0, 1)`，正确读取应为 `(1, 0, 0)`。

参考修复是在已确认布局和语义的权重字段中，将第 2 字节镜像到未使用的第 0 字节：

```text
原始：00 00 FF 00
修复：FF 00 FF 00
```

这样既保留原始权重字节，也让当前错误的 `(0, 1)` 读取路径得到预期的前两个权重分量。该修复不修改骨骼索引、骨骼矩阵、动画或着色器。

详细说明见 [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md)。

## 当前兼容性状态

| 客户端 | 状态 |
|---|---|
| 国服 2.4.2.1 build 1013 | 参考包覆盖 6,761 个布局已检查的资源；仅在同一回放中实测受测轮组 |
| 国服其他版本 | 未验证；必须重新扫描资源 |
| 欧服 / 美服 / 亚服及其他区域 | 未验证；不能仅凭版本号相同推断资源兼容 |
| 其他 CrossOver / D3DMetal 版本 | 未验证 |
| DXMT | 本项目修复目标不是 DXMT；应先确认是否仍有相同故障 |

每次游戏更新、服务器切换或资源布局变化，都必须重新分析。不要把“版本号相同”当成资源字节完全相同的证据。

## 生成与安装原则

1. 从用户本机合法安装的客户端读取资源；原始游戏文件只读。
2. 先识别资源容器、模型路径、顶点流和顶点声明，再判断是否满足修复条件。
3. 只修改已经证明受影响的底盘资源；不符合条件或无法确认的资源必须跳过并报告。
4. 输出仅包含必要资源覆盖项的版本专用 `.wotmod`。
5. 先在独立工作目录生成和校验；未经用户明确同意，不要写入游戏安装目录或启用 Mod。
6. 用同一战斗回放或可复现测试验证轮组位置、旋转动画和附近车辆表现。
7. 保留原始文件；提供禁用/回滚步骤。

具体要求见 [AGENTS.md](AGENTS.md) 和 [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md)。

## 重要提醒

- 参考补丁是自制客户端资源覆盖，**未经 Wargaming 官方针对该补丁的审核或认可**。本仓库不保证其符合所有服务器的 Mod 规则，也不承诺零封号风险。
- 不要将完整游戏模型、贴图、声音、游戏包、GPU 抓帧或生成的 2.4 GB Mod 上传到本仓库或公开文件托管服务。
- 不要将本地游戏目录、账号信息、登录凭据或私人日志提交到 Issue / Pull Request。
- 本项目与 Wargaming、Apple、CodeWeavers 均无隶属或官方合作关系。
- 本仓库目前尚未添加软件许可证；不要默认仓库内容已授予再分发许可。游戏资源始终不属于本项目。

## 文档

- [AGENTS.md](AGENTS.md)：Codex / AI 编程代理必须遵循的操作规范
- [AI_PROMPT.md](AI_PROMPT.md)：可直接复制给 AI 的任务提示词
- [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md)：GPU 抓帧、顶点属性和修复原理
- [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md)：从本地客户端到 Mod 的完整工作流
- [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)：服务器、客户端和图形后端兼容性
- [docs/TESTING.md](docs/TESTING.md)：静态校验、回放验证和回滚
- [docs/PRIVACY_AND_LEGAL.md](docs/PRIVACY_AND_LEGAL.md)：游戏资源、隐私和规则边界
- [tools/README.md](tools/README.md)：当前工具状态

---

# English

This repository documents an AI-assisted workaround for a World of Tanks chassis/road-wheel skinning issue observed on macOS through CrossOver with the D3DMetal backend.

Give this repository URL to Codex or another coding agent with access to the local game installation. The agent should inspect the user's own client resources, verify whether the same vertex-attribute issue exists, and build a client-specific `.wotmod`.

This is **not** a prebuilt universal patch. The repository does not contain or redistribute World of Tanks assets.

## Verified reference environment

- Apple M5
- macOS 27.2.1 (26B131)
- CrossOver Preview 20261211
- D3DMetal 4.0b4
- D3D11 Feature Level 11_0
- World of Tanks CN 2.4.2.1, build 1013
- 6,761 chassis resources scanned
- Reference output: `local.d3dmetal_chassis_weights_1.0.0.wotmod`, approximately 2.4 GB

## Confirmed reference workaround

The captured Metal input path read the two-component `BLENDWEIGHT` attribute from byte channels `(0, 1)`, while the inspected resource layout required `(2, 1)`. For the confirmed one-bone weight pattern `00 00 FF 00`, mirroring byte 2 into the unused byte 0 produces `FF 00 FF 00`.

The workaround preserves the original weight byte, bone indices, bone matrices, shaders, and animation data. It is valid only after an agent independently verifies the same layout and semantics in the target client.

## Compatibility

Only the CN 2.4.2.1 build 1013 client has been validated. Other regions, client builds, and D3DMetal versions are unverified. A matching version string is not proof that the underlying assets are identical.

## Safety and legal boundaries

The custom workaround has not been reviewed or endorsed by Wargaming. This repository does not guarantee compliance with every regional fair-play policy or guarantee zero account risk. Do not upload or redistribute game assets, GPU captures, or generated multi-gigabyte mods through this repository.

Start with the [English prompt](AI_PROMPT.md#english), [local workflow](docs/AI_WORKFLOW.md#english), and [builder instructions](tools/README.md#english). The builder works from a verified manifest; it does not scan the installation itself. It passed synthetic tests, not a live-client integration test.
