# 兼容性 / Compatibility

| 客户端或后端 | 已知情况 |
|---|---|
| 国服 2.4.2.1 build 1013，CrossOver Preview 20261211，D3DMetal 4.0b4，Apple M5 | 本地参考包覆盖 6,761 个通过布局扫描的底盘资源，约 2.4 GB；同一回放验证了受测轮组，不代表逐车或逐涂装实测。 |
| 国服其他构建；EU / NA / ASIA / 其他地区 | 未验证。必须重查实际生效资源、顶点声明和加载方式。相同版本字符串不等于资源相同。 |
| DXMT | 独立测试 18/18 通过。不是此修复的目标。 |
| 其他 D3DMetal / CrossOver 版本 | 未验证。使用新版时先用无 Mod 的回放检查上游是否已修；如果已修，应禁用本地补丁。 |

本项目的打包工具目前通过合成数据测试；它不是此前实机参考包的构建脚本，也未随该旧包在游戏中实测。覆盖的目标是负重轮蒙皮异常，不承诺解决所有履带或狙击视角故障。

## English

The reference workaround was tested in one CN 2.4.2.1 build 1013 replay on an M5 with CrossOver Preview 20261211 and D3DMetal 4.0b4. The local package covered 6,761 layout-checked assets, not 6,761 in-game tests. Other client regions, builds and backends are unverified. Use a clean replay after updates and remove the workaround when no longer needed. The repository's builder is tested with synthetic fixtures, not yet with the live client. This is a road-wheel skinning workaround, not a blanket fix for every track or sniper-view issue.
