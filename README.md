<div align="center">
  <h1>WoT D3DMetal Chassis Compatibility</h1>
  <p>
    <strong>《坦克世界》macOS / CrossOver / D3DMetal 底盘轮组兼容性修复</strong><br>
    <sub>面向本地 AI 编程代理的故障验证与客户端专用打包工作流</sub>
  </p>
  <p>
    <a href="#quick-start">快速开始</a> · <a href="#mechanism">故障与修复</a> · <a href="#compatibility">兼容性</a> · <a href="#docs">文档</a> · <a href="README.en.md">English</a>
  </p>
</div>

> **说明**：本仓库不提供可直接下载的通用补丁，也不分发游戏资源。它记录故障证据、验证步骤和清单式打包工具，供能访问本机游戏文件的本地 AI 编程代理，为特定客户端生成 `.wotmod`。

典型表现：近距离观察移动中的坦克时，一排负重轮脱离底盘，围绕同一个错误支点旋转；改变观察距离后，异常可能消失。

<a name="quick-start"></a>
## 快速开始：交给本地 AI

准备一个已合法安装的《坦克世界》客户端、一个能访问本地文件并运行命令的编程代理，以及一个可复现问题的回放时间点。把仓库地址和以下提示词交给 Codex 等本地 AI：

```text
请阅读以下仓库的 README.md、AGENTS.md、AI_PROMPT.md 和 docs/：
https://github.com/nukewarrior/wot-d3dmetal-chassis-compat

请为本机《坦克世界》检查 D3DMetal 负重轮异常，并生成客户端专用的 .wotmod。
先只读确认地区、完整版本/构建号、CrossOver/D3DMetal 版本、复现车型和实际生效资源；
核实顶点段边界与 BLENDWEIGHT 布局，不能确认的资源一律跳过。先做单车清单并 dry-run，
确认只修改已验证的填充字节后，再在独立工作区打包。不要安装依赖、修改原始文件、上传资源或输出；
未经我同意，不要安装 Mod 或启动游戏。
```

AI 需要本地文件访问和命令执行能力。只能浏览网页的聊天代理无法扫描游戏目录，应先列出所需的最小元数据或样本，而不是声称已完成分析。

仓库包含一个[清单式打包工具](tools/README.md)：它只处理已核实的暂存资源和本地 manifest，不解析游戏包，也不会自动发现资源；工具本身只读写本地文件，不联网。测试使用合成数据，尚未在真实客户端加载验证。大包会自动拆成多个禁用 ZIP64 的经典 ZIP，每包最多 1.8 GiB；按工具输出整套使用，不要与旧包混用。

<a name="mechanism"></a>
## 故障与修复机制

| 项目 | 已验证基准 |
|---|---|
| 设备 / 系统 | Apple M5 / macOS 27.2.1 (26B131) |
| CrossOver / D3DMetal | Preview 20261211 / D3DMetal 4.0b4 |
| 图形接口 | D3D11 / Feature Level 11_0 |
| 客户端 | 国服 2.4.2.1，build 1013 |
| 已扫描资源 | 6,761 个底盘资源 |
| 参考包 | `local.d3dmetal_chassis_weights_1.0.0.wotmod`，约 2.37 GiB（经典 ZIP） |

在该环境的 GPU 抓帧和 Metal 中间代码中，已确认：

- 顶点步长为 40 字节。
- `BLENDINDICES` 位于偏移 24，D3DMetal 按 `(2, 1, 0)` 读取。
- `BLENDWEIGHT` 位于偏移 28，资源布局预期按 `(2, 1)` 读取，D3DMetal 4.0b4 实际按 `(0, 1)` 读取。
- 着色器用 `1 - x - y` 推导第三权重。因此权重字节 `00 00 FF 00` 被错误解为 `(0, 0, 1)`，预期为 `(1, 0, 0)`，轮组可能错误使用同一骨骼矩阵。

参考绕行方案只对已核实的布局，把第 2 字节镜像到未使用的第 0 字节（从 0 开始计数）：

```text
原始：00 00 FF 00
修复：FF 00 FF 00
```

这样错误的 `(0, 1)` 读取路径会得到预期的前两个权重分量。原有权重分量、第三权重计算、骨骼索引、骨骼矩阵、着色器和动画逻辑均不修改。完整证据见 [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md)。

<a name="compatibility"></a>
## 兼容性状态

| 客户端或后端 | 状态 |
|---|---|
| 国服 2.4.2.1 build 1013 | 参考包覆盖 6,761 个通过布局检查的底盘资源；同一回放只目视验证了受测轮组 |
| 国服 2.4.2.2 | 6,757 个资源拆成两个经典 ZIP 后本地测试通过，见[兼容性记录](docs/COMPATIBILITY.md) |
| 国服其他版本 | 未验证；每次更新都必须重新扫描资源和顶点布局 |
| 欧服 / 美服 / 亚服及其他地区 | 未验证；相同版本号仍须重新核实资源字节 |
| 其他 CrossOver / D3DMetal 版本 | 未验证；升级后先用无 Mod 回放确认是否仍有问题 |
| DXMT | 独立测试 18/18 通过；不是本修复的目标 |

> **上游状态**：该问题已连同故障分析和独立复现实验结果反馈给 Apple 与 CodeWeavers。目前尚未确认上游修复；本项目提供的是临时兼容性绕行方案。官方更新后，先在不加载 Mod 的情况下复测同一回放，再决定是否停用本地补丁。

<a name="workflow"></a>
## 生成、验证与安装

1. 从用户合法安装的客户端只读检查资源，先确认地区、完整构建号、渲染后端、复现车型和实际生效资源。
2. 通过资源段表、顶点声明和权重语义证明布局符合条件；不符合或无法确认的资源跳过并记录。
3. 只把已核实资源放入独立暂存目录，按 [tools/README.md](tools/README.md) 生成 manifest，先对单车运行 `--dry-run`。
4. 核对路径、哈希、流范围和变化字节数后，在暂存目录及游戏目录之外生成 `.wotmod`。输出只应包含必要车辆几何资源。
5. 未经用户明确同意，不安装 Mod 或启动游戏。确认对应版本的 `mods/<版本>/` 目录后，按工具列出的全部分包整套安装，不覆盖现有 Mod，并用同一回放做无包/有包 A/B 验证。
6. 保留原始文件；退出游戏后移出本次全部分包即可回滚。客户端更新后重新分析，不要直接复用旧包。

详细步骤与检查项见 [docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md) 和 [docs/TESTING.md](docs/TESTING.md)。

<a name="privacy"></a>
## 范围、隐私与合规

- 参考包属于自制客户端资源覆盖，未获 Wargaming 审核。使用前查阅目标服务器的现行 Mod 规则；无法确认时只做本地回放，不用于在线对局。
- 只从用户合法安装的客户端本地构建，不绕过反作弊，不修改视野、对局信息或游戏逻辑。
- 不要上传游戏模型、贴图、音频、游戏包、GPU 抓帧、回放、日志、生成包、真实资产哈希清单、机器路径、账号信息或凭据。
- 本项目与 Wargaming、Apple、CodeWeavers 均无隶属或官方合作关系。
- 仓库目前未声明软件许可证；不要默认仓库内容可再分发。游戏资源归各自权利人所有。

<a name="development"></a>
## 开发与测试

打包工具使用现有 Python 3.9+ 标准库，不需要安装依赖。合成数据测试可通过以下命令运行：

```bash
python3 -m unittest discover -s tests -v
```

<a name="docs"></a>
## 文档

- 开始与操作：[AI_PROMPT.md](AI_PROMPT.md)、[docs/AI_WORKFLOW.md](docs/AI_WORKFLOW.md)、[tools/README.md](tools/README.md)
- 证据与验证：[docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md)、[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)、[docs/TESTING.md](docs/TESTING.md)
- 代理与规则边界：[AGENTS.md](AGENTS.md)、[docs/PRIVACY_AND_LEGAL.md](docs/PRIVACY_AND_LEGAL.md)
