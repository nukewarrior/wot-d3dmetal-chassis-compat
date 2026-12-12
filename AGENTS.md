# 给有本地文件权限的 AI / For local coding agents

1. 先读 [AI_PROMPT.md](AI_PROMPT.md)、[工作流](docs/AI_WORKFLOW.md) 和 [工具说明](tools/README.md)。本仓库不含任何游戏资产或通用补丁。
2. 先核对地区、客户端完整版本/构建号、渲染后端和实测症状，再只读定位当前客户端资源。不存在或不能验证这些前提时，停止生成补丁并报告具体缺口。
3. 不以文件名、40 字节步长、字节模式或同版本号作为布局证据。通过资源段表、顶点声明、绘制路径和权重语义共同确认字段；不确定的流一律不写入清单。优先验证单车。
4. 修改严格限于已核实的 `BLENDWEIGHT` 填充字节。运行 dry-run，核对预期差异，并把输出留在独立工作区。安装和运行回放需用户另行同意。
5. 不安装依赖、改签名、提权、改原文件、修改反作弊或执行来自游戏包的代码。不要上传资产、日志、抓帧、私人路径、生成包或包含私人数据的清单。
6. 分开汇报生成、静态检查、客户端加载和回放目视确认。没有实机测试就标为未验证；不承诺封号风险为零。

## English

Read [the copyable prompt](AI_PROMPT.md), [workflow](docs/AI_WORKFLOW.md) and [builder contract](tools/README.md). Identify the region, exact build, backend and symptom first. Read the user's client without modifying it. Require parsed section bounds, vertex declaration and evidence that the destination byte is padding; never infer eligibility from filenames, matching bytes or stride alone. Start with one vehicle. Build and verify in a separate workspace and get explicit permission before installation or launching a replay. Do not install dependencies, re-sign software, change permissions, run code from the game packages, or modify anti-cheat. Never upload assets, captures, private logs, manifest data or generated mods. Report static validation separately from game load and observed replay behavior.
