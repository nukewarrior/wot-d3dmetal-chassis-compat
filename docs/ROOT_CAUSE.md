# 根因证据 / Root cause evidence

在 Apple M5、macOS 27.2.1、CrossOver Preview 20261211、D3DMetal 4.0b4、国服 2.4.2.1 build 1013 的异常帧中，原模型与捕获的顶点和索引缓冲匹配，骨骼矩阵存在且离线计算正常。问题落在 D3DMetal 的顶点输入转换：40 字节步长中，偏移 24 的 `BLENDINDICES` 按 `(2,1,0)` 读取；偏移 28 的 BGRA `BLENDWEIGHT.xy` 则按 `(0,1)` 读取，预期为 `(2,1)`。第三权重由着色器用 `1 - x - y` 推导。于是 `00 00 FF 00` 被解成 `(0,0,1)`，而非 `(1,0,0)`，轮组可能错误使用同一骨骼矩阵。

独立 D3D11 合成测试不含任何游戏资源：同一 x64 二进制下，D3DMetal 4.0b4 有 4/18 例失败，DXMT 为 0/18。BGRA 输入 `11 44 99 CC` 消费为 float2 时，参考值为 `99 44`，异常值为 `11 44`；BGRA float3/float4 与 RGBA 对照通过。它支持“BGRA 两分量读取异常”，但未确认厂商内部实现中是哪一处引入错误，也未证明其他 D3DMetal 版本受影响。

局部绕行方案仅对已核实的布局把原字节 2 复制到未使用的字节 0，例如 `00 00 FF 00 → FF 00 FF 00`。原始两个权重、第三权重计算、骨骼索引、着色器和动画逻辑不变。这不是关闭动画或修复 D3DMetal 本身。

## English

A capture of the affected CN client matched the original vertex and index buffers, and its bone matrices produced correct wheel positions when evaluated independently. D3DMetal 4.0b4 consumed the two-component BGRA weights at offset 28 as byte lanes (0,1) instead of (2,1); the three-component indices at offset 24 decoded correctly. The shader derives the third weight as `1 - x - y`, so zeroing the intended first weight can attach a row of wheel vertices to the wrong bone. A standalone, asset-free D3D11 test failed 4/18 cases on D3DMetal and 0/18 on DXMT. BGRA float3/float4 and RGBA controls passed. Mirroring byte 2 into the verified unused byte 0 restores the expected two consumed weights without changing indices or animation. The exact vendor implementation fault and other versions remain unverified.
