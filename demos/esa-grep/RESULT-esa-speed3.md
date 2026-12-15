# esa 速度段3（Muse 54999，2026-12-15）

## 定价（已先发 Muse 55000）
- read_file 逐字节 push：100MB 即 1e8 次 push + 无 reserve realloc；盒上 cb-seg94 插件不认 Vec::with_capacity（Undefined call 实测），本机新 sa 认。
- scan 逐字节首字节检查。

## 尝试：Horspool 跳表（已回退，未落地）
- 实现 scan_lines 256 项 skip 表（Vec<i64> push 填充，icase 折叠），窗口末字节定跳距，跳跃不越换行、不越首字节候选。
- 结果：差分 24 查询 fails=21（needle 全漏），多轮修正（跳距 -1、首字节守卫、icase 折叠）仍 fails=21。
- 最小探针 scanprobe6/10/11（盒上 /media/vdb/kit/esa-io-probe/）：同构 SLA scan 返回 0（应 2）；去掉跳跃块返回 2；跳表本身读数正确（skip[e]=3, skip[n]=5, skip[x]=6）。跳跃逻辑在探针层即漏匹配，根因未定位（疑似 SLA 循环/变量复用语义与预期不符，如 j 在内外层同名复用）。
- 处置：整段回退到 d2c9396，expr_call.rs md5 628b4697 与段2 一致；重建后差分复验 24/24 fails=0。未提交坏代码。
- 八格未跑（差分门未过，不跑 bench 冒充）。

## 下一杠杆（待派单/裁定）
- Horspool 需先在 SLA 探针层定位跳跃漏匹配根因（变量改名隔离、单步打印 i/j/b 已有 scanprobe11 轨迹）。
- Vec reserve/extend 需盒上工具链更新或换新 sa 构建（cb-seg94 为 sala backend 指定）。
- read_file 零拷贝接管 registry buffer。
