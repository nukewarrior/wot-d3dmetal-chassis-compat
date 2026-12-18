# 验证与回滚 / Testing and rollback

- **生成前**：保存目标客户端版本、运行时后端、复现车辆和回放时间点；留意其他底盘 Mod 是否覆盖同一资源。先用 `--dry-run` 检查输入哈希、流范围和变化字节数。
- **静态验证**：解包到临时目录或直接读取 ZIP。对每个资源确认路径一致、CRC 正常、大小不变，且每一处差异都满足 `stream_offset + 40*n + 28`，新值等于原字节 `+2`。确认包里只有车辆几何资源，没有脚本或 DLL。
- **得到用户同意后再安装**：确认该客户端版本的 `mods/<版本>/` 目录，整套安装本次输出，不覆盖原 Mod；先用本地回放测试，并由日志确认加载成功。
- **同一回放作 A/B**：保持渲染器、画质、回放时间和视距不变，分别无包/有包检查轮组位置、轮子自转、附近车辆，以及狙击视角是否引入回归。加载成功与画面修复分开记录。不要把未测车型记作通过。
- **回滚**：退出游戏，将本次全部分包移出 Mod 目录，再开同一回放确认原状态；更新客户端时不要把旧包直接复制到新版本目录。

跨包核对清单，每个资源恰好出现一次。逐包检查大小 ≤ 1.8 GiB、无压缩、无 ZIP64 结束记录或扩展字段、中央目录偏移无占位符。仅通过 CRC 校验仍可能漏掉格式问题。

## English

Dry-run first, then verify paths, archive CRC, sizes and exact byte diffs. With user permission, install all parts from this build together in the verified versioned mods directory. Check the client log for loading separately from replay visuals. Use the same replay, timestamp, renderer and settings for an A/B check of wheel position, spin, nearby vehicles and sniper-view regressions. To roll back, exit the game and remove all parts from this build. Do not carry them into an updated build without revalidation.

Check that each manifest entry occurs exactly once across the set. Verify each archive is stored, at most 1.8 GiB, and free of ZIP64 end records, extra fields and offset sentinels. CRC checks alone can miss format incompatibilities.
