# 本地生成流程 / Local workflow

1. **记录基准**：地区、客户端版本及构建号、本次实际加载的 D3DMetal、复现车辆/涂装/视距。用同一场回放对照无 Mod 的 D3DMetal 与可用的正常后端；DXMT 已正常时不要为它打补丁。
2. **定位生效资源**：从相应车型的底盘模型引用追到实际加载的材质、顶点布局和几何段，区分默认/涂装、LOD、正常/受损状态。用现有可用的只读解析能力列出容器成员（ZIP 兼容包可用 Python `zipfile`），记录原始游戏资源键及包来源。遇到多个包同名，用当前客户端的加载优先级解析；无法确定就停。不要解包整个客户端。
3. **验证每条流**：从文件段表得到绝对偏移与段长，从声明/段头得到顶点数和格式。证明流范围完全落在段内、步长 40、索引偏移 24、权重偏移 28，且 BGRA float2 应取字节 2、1，字节 0 在该目标路径确为填充。两个权重的整数和不能大于 255。不能仅靠搜索字节猜偏移；多种布局、声明或识别不到的变体不在工具支持范围内。
4. **分离输入与输出**：只把可验证的资源复制到临时 `stage/vehicles/…`，保留完整资源路径。记录原输入 SHA-256、每条流的绝对偏移、数量与预计差异字节数，按[清单契约](../tools/README.md)写入本地 manifest。没有本地读权限、足够证据或适用解析器时，不生成清单、不盲改。
5. **单车型试构建**：运行 dry-run；位置、数量或哈希不符则停止。构建在工作区，检查 ZIP 的覆盖路径、CRC、文件长度及差异只落在指定填充字节。确认目标客户端的加载器使用 `res/` 资源覆盖和不压缩 ZIP 后，再使用本工具的包输出。先做单车；扩大覆盖前必须逐资源重新核实。详见 [验证与回滚](TESTING.md)。
6. **核对分包**：记录 dry-run 的包数。按工具输出清单核对所有独立的经典 ZIP，每包最多 1.8 GiB。保留分包，禁用 ZIP64，不要合并或与旧包混用。

## English

Record the region, exact client build, active renderer and vehicle/style; establish a clean replay baseline. Follow the active model and material references into the actual geometry, distinguishing skins, LODs and states. Resolve duplicate package members by the client's real load order; never guess. Parse section bounds, vertex counts and declarations before recording absolute stream offsets. Require the supported 40-byte layout, BGRA float2 weights at +28, and evidence that byte 0 is unused. Do not search for a byte pattern and patch whatever happens to match. Stage verified files only, using the original resource paths, and record their hashes and expected change counts. Dry-run on a single vehicle, verify the data-only archive, and expand only with fresh per-resource evidence. Verify the target loader accepts the archive layout. The builder does not discover streams or prove compatibility.

Compare the dry-run count with the actual output list. Keep all independent classic ZIP parts together, each at most 1.8 GiB. Avoid ZIP64, merging parts or mixing builds.
