# 可复制的 AI 提示词 / Copyable agent prompt

默认中文。把下方任一提示词连同仓库 URL 交给**能访问游戏安装目录的本地编程代理**。

```text
请阅读 https://github.com/nukewarrior/wot-d3dmetal-chassis-compat 的 README、
AGENTS.md、docs/AI_WORKFLOW.md 和 tools/README.md。
帮我为本机《坦克世界》生成针对 D3DMetal 负重轮异常的 .wotmod。
先只读确认地区、完整客户端版本/构建号、CrossOver/D3DMetal 版本和复现车型。
核实受到影响的底盘资源、顶点段边界与 BLENDWEIGHT 声明；不能证明兼容的
资源一律跳过。先为复现车型生成清单并 dry-run，验证只改预期的填充字节，
再用本仓库的工具在独立工作区生成 .wotmod。不安装依赖，不改原始文件，
不上传资产或输出。列出生成文件、实测范围、跳过项、安装与回滚方法。
未经我另行同意，不要安装 Mod 或启动游戏。
```

## English

```text
Read the README, AGENTS.md, docs/AI_WORKFLOW.md and tools/README.md at
https://github.com/nukewarrior/wot-d3dmetal-chassis-compat.
Build a client-specific .wotmod for the D3DMetal road-wheel issue from my
local World of Tanks installation. First identify my region, exact client
version/build, CrossOver/D3DMetal version and reproducible vehicle.
Inspect the original resources read-only and verify the stream bounds,
declaration and weight semantics. Skip unverified resources. Start with
one affected vehicle, create a local manifest and dry-run the builder.
Check that only the intended padding bytes change, then build in a separate
workspace. Do not install dependencies, alter the game or upload assets.
Report output, tested scope, skipped files and rollback. Ask before installing
the mod or launching the game.
```
