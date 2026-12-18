# 清单式打包工具 / Manifest-based builder

使用已有 Python 3.9+ 标准库，不安装依赖。工具只接收**已确认**布局的暂存资源，不解析 WoT 游戏包，也不自行确定顶点位置。

```bash
python3 tools/build.py --source ./stage --manifest ./local-manifest.json --dry-run
python3 tools/build.py --source ./stage --manifest ./local-manifest.json --output ./local.chassis-compat.wotmod
python3 -m unittest discover -s tests -v
```

`stage` 目录下存放 `vehicles/…`，输出路径应在暂存目录和游戏目录以外。以下是**结构示意**，不是可直接套用的真实清单：

```json
{
  "schema": 1,
  "layout": "bgra-float2-stride40-weight28",
  "region": "CN",
  "client_version": "2.4.2.1",
  "client_build": "1013",
  "entries": [{
    "path": "vehicles/example/Chassis.primitives_processed",
    "sha256": "<由本地原始资源计算的 64 位小写十六进制 SHA-256>",
    "streams": [{"offset": 64, "count": 10, "expected_changes": 8}]
  }]
}
```

`offset` 是**相对于未压缩资源文件开头**的首顶点偏移，不是相对于顶点段或 .pkg 的偏移。`count` 为该流的顶点数；`expected_changes` 为该流原字节 0 与字节 2 不同的权重字段个数。没有变化的流不写入清单。路径保留游戏资源键，输出时统一加 `res/`。工具拒绝哈希变动、重复路径、越界/交叠范围、非法权重和计数不符，且不覆盖已有输出。只输出不压缩的数据包，回读每项做 SHA-256 校验。布局与包结构仍须针对当前客户端确认。

### 输出规则

- 单包沿用指定文件名。若指定 `--output ./fix.wotmod` 且需要分包，工具只生成 `fix.part1.wotmod`、`fix.part2.wotmod` 等独立文件。用空目录构建，按终端列出的文件整套使用。已有目标文件会中止构建。
- 按清单顺序写入经典 ZIP，禁用 ZIP64。每包最多 1.8 GiB（含文件头、UTF-8 路径和中央目录），最多 65,534 项。单个资源放不下时直接报错。dry-run 也会计算包数。
- 工具在输出目录内暂存所有分包，检查归档结构和每项 SHA-256 后通过硬链接发布。请使用支持硬链接且有足够空间的文件系统。

## English

Use existing Python 3.9+ without installing dependencies. Stage only verified resources. The manifest offset is absolute within the uncompressed primitive file; the count is the stream's vertex count, and expected_changes is the number of weight fields whose byte 0 differs from byte 2. Omit unchanged streams. The builder checks hashes, ranges, path safety, normalized weights and counts, packages data under `res/` in a stored ZIP, and verifies the result by reopening it. It does not parse game assets or prove that provided offsets are semantically correct. Verify the target loader and use the test suite for synthetic checks.

### Output rules

A single archive keeps the requested name. For multiple parts, `--output ./fix.wotmod` produces only `fix.part1.wotmod`, `fix.part2.wotmod`, etc. Each is an independent stored ZIP. Build in an empty directory and use the whole set printed by the tool. Existing targets stop the build.

The builder disables ZIP64 and preserves manifest order. Each part holds up to 65,534 entries and 1.8 GiB including headers, UTF-8 names and the central directory. An oversized resource fails the build. Dry runs report the planned count. Use a filesystem with hard links and enough space to stage all parts. The builder checks archive structure and member SHA-256 hashes before linking the outputs.
