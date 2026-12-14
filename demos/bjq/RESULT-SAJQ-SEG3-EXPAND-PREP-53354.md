# sajq 第三段扩面探针（tier 外，待 muse 裁段方向）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354（头 f7c5c27）。
地面真值 bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq），jq-1.7（/usr/bin/jq）仅作分类参考。
sajq 双后端二进制为步7 最终构建（sajq.sla md5 bb1413b5）。
harness：demos/bjq/seg3-expand-gtprobes.py（md5 4a0862c6），日志 seg3-expand-run2.log。

## 方法

枚举 jq 内建面 387 格（格式串、字符串、数学、数组/对象、类型过滤、日期、生成器/控制、更新赋值、解构、数字打印），
每格现跑 bjq、sajq(llvm)、sajq(asm)、jq-1.7，比 rc/stdout 与程序名归一后的 stderr。
分类：MATCH（bjq 接受且 sajq 双后端逐格一致）、SAJQ-DIFF（bjq 接受 sajq 不一致）、
SAJQ-ACCEPTS（bjq 拒绝 sajq 接受，静默接受）、BJQ-MISSING（jq 接受 bjq 拒绝，在认领面外）、
BOTH-REJECT（双方拒绝）。

## 读数

cells=387：MATCH 211、SAJQ-DIFF 15、SAJQ-ACCEPTS 0、BJQ-MISSING 119、BOTH-REJECT 42、
STDERR-DIFF 12（全部在日期族）、后端分歧 0。

- tier 外认领面除日期族外全 MATCH：格式串（@csv/@tsv/@sh/@uri/@html/@base64/@base64d 含转义边界）、
  字符串族、sort/group/unique/min/max_by、walk、combinations、range/limit/first/nth、
  更新赋值全族、解构、foreach/reduce、def 高阶与 $参数、数字打印，含第二轮 135 格边界格。
- 静默接受 0 格；双后端分歧 0 格。

## 唯一真缺口：日期族（SAJQ-DIFF 15，全部）

bjq 有 fromdateiso8601/fromdate 与 todateiso8601/todate，sajq 编译期拒绝（a name that is not a builtin）。
GT 已钉死（现跑 bjq）：

- fromdateiso8601/fromdate：只认严格格式 "%Y-%m-%dT%H:%M:%SZ"。小数秒、时区偏移、无 Z、纯日期均 rc5，
  消息为 date "<原串>" does not match "%Y-%m-%dT%H:%M:%SZ"；月 13、日 32、时 25 同消息。
  非闰年 2 月 29 日滚动到 3 月 1 日（2023-02-29 -> 1677628800），不报错。
  年份 0001..9999 可用（-62135596800..253402300799），1970 前负秒正常。
  类型错 rc5：a number is not a date string / null is not a date string（其余类型措辞实现段补钉）。
- todateiso8601/todate：秒数转 "%Y-%m-%dT%H:%M:%SZ"；小数秒截断（1767323045.5 -> ...05Z）；
  负秒正常；大于 253402300799 rc5，消息 the date's seconds are out of range；
  字符串输入 rc5，消息 a string is not a number of seconds。
- 与 jq 的分歧（GT 以 bjq 为准）：jq 拒绝 1969-12-31T23:59:59Z 而 bjq 接受（-1）；
  jq 接受 10000 年而 bjq 拒绝。

## BJQ-MISSING（119，认领面外，双方同等拒绝）

与 bjq.md Limits 自述一致：paths/leaf_paths/path/getpath/setpath/delpaths/pick、input/inputs、
env/$ENV、label/break；另有超越函数全族（sqrt/exp/log/三角/双曲/pow/hypot/infinite/nan 等）、
any/all、flatten、with_entries、类型过滤 scalars/nulls/booleans/numbers/strings/arrays/objects/iterables、
now/$__loc__/$__progname、strptime/strftime/mktime/gmtime/localtime、?// 解构、递归下降 ..、limit 负数。
两格形式性待复核：recurse(.a? // empty)（步4 recurse 118 格曾全过，疑 ? 组合形式差异）、
halt_error（rc 即退出码，分类口径不适用）。

## 五项自检

1. 差分对比：387 格期望全部现跑 bjq 产生，sajq 双后端逐格比 rc/stdout/归一 stderr。
2. 三类反例：静默接受 0 格（SAJQ-ACCEPTS=0）；误译仅日期族缺失 15 格（误拒形态，编译期拒绝）；
   误拒面由 BJQ-MISSING/BOTH-REJECT 分类与 bjq.md Limits 交叉核对，无 sajq 独有误拒（日期外）。
3. 语料卫生：探针先跑 bjq 定口径，jq 仅分类；未按 sajq 现行为调整语料。
4. 仓内 harness：seg3-expand-gtprobes.py 在 demos/bjq，BJQ_BIN/JQ_BIN/SAJQ_BIN 可覆盖，第三方可复现。
5. 认领面清单：每族均有正例、类型错与边界格；日期族错误消息逐字钉死（见上）。

## 下一步（待 muse 裁）

建议第三段先补日期族四内建（fromdateiso8601/fromdate/todateiso8601/todate，含错误消息与滚动语义），
关闭 tier 外唯一缺口；其余待裁不变：?// 认领面、safd E2BIG、EXPAND 暂停、入仓推送待 53391。
