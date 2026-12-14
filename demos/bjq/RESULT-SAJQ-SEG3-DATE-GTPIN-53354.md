# sajq 第三段日期族 GT 补钉（实现前准备，待 muse 裁开段）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
地面真值 bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq），现跑产生全部期望。
harness：demos/bjq/seg3-date-gtpin.py（67 格，日志 seg3-date-gtpin-run1.log）加第二轮 20 格边界/转义探针。
sajq 现状：双后端均编译期拒绝（a name that is not a builtin，rc3），67 格全 DIFF 属预期，待实现后复跑归零。

## 更正前报一处口径

前报（RESULT-SAJQ-SEG3-EXPAND-PREP-53354.md）称 fromdate 年份 0001..9999。本轮实测：0000 年可接受，
0000-01-01T00:00:00Z -> -62167219200，0000-02-29 -> -62162121600（0 年按 400 整除为闰年）。
fromdate 与 todate 范围不对称：todate 拒绝 0000 年秒数（-62167219200 报 out of range），
故 fromdate|todate 对 0000 年日期在 todate 步 rc5。

## fromdateiso8601 / fromdate 模型

- 严格格式 "%Y-%m-%dT%H:%M:%SZ"：年 4 位、月日时分秒各 2 位，T/Z 大写，前后无空白；
  小数秒、偏移、无 Z、小写 t/z、空格分隔、非补零月均 rc5。
- 字段范围校验：月 1..12、日 1..31、时 0..23、分 0..59、秒 0..60。越界（月 00/13、日 00/32、
  时 24、分 60、秒 61）rc5，消息 date "<原串>" does not match "%Y-%m-%dT%H:%M:%SZ"。
- 范围内溢出按民用历算术滚动，不报错：非闰 2/29 -> 3/1（2023、1900 均然，2000 与 0000 为闰年正常）；
  2/31 -> 3/3（1677801600）；4/31 -> 5/1；6/31 -> 7/1；秒 60 -> 下一分钟
  （23:59:60 -> 次日 00:00:00，9999-12-31T23:59:60Z -> 253402300800，fromdate 无上界复检）。
- 类型错 rc5，措辞全钉：a boolean is not a date string / an array is not a date string /
  an object is not a date string / a number is not a date string / null is not a date string。
- 错误消息中原串原文嵌入、不转义：含引号、反斜杠、换行、制表符、非 ASCII 与 NUL 均原样输出；
  try/catch 捕获的消息同文（无程序名前缀）。

## todateiso8601 / todate 模型

- 先对原始数值做范围校验：[-62135596800, 253402300799] 闭区间，界外 rc5
  the date's seconds are out of range。原始值判界：253402300799.9 与 -62135596800.5 均界外。
- 界内向零截断小数秒：-0.5 -> 1970-01-01T00:00:00Z，-0.999 -> 同，1767323045.5 -> ...05Z。
- 类型错 rc5，措辞全钉：a boolean is not a number of seconds / an array is not a number of seconds /
  an object is not a number of seconds / null is not a number of seconds /
  a string is not a number of seconds。

## 组合语义

fromdate|todate 与 todate|fromdate 往返恒等（界内）；map(fromdate) 逐元素；
[fromdate,todate] 对字符串输入在 todate 步 rc5（a string is not a number of seconds）；
fromdateiso8601 == fromdate、todateiso8601 == todate（别名同义）。

## 五项自检

1. 差分对比：87 格期望全部现跑 bjq 产生，sajq 双后端逐格比 rc/stdout/归一 stderr。
2. 三类反例：静默接受面（字段越界、格式变体、五类型错）全覆盖；误译面以滚动格与往返格钉死；
   误拒面（0000 年、秒 60、2/31）已探明为接受并滚动。
3. 语料卫生：期望只来自 bjq 现跑，未按 sajq 现行为（编译期拒绝）调整语料；前报年份口径错误已更正。
4. 仓内 harness：seg3-date-gtpin.py 在 demos/bjq，BJQ_BIN/SAJQ_BIN/SAJQ_ASM_BIN 可覆盖，第三方可复现。
5. 认领面清单：四内建各有正例、五类型错、边界与组合格；错误消息逐字钉死（含不转义规则）。

## 下一步（待 muse 裁）

裁日期段开段后：sajq.sla 补四内建（字段解析、民用历 days-from-civil 与逆运算、上述校验与措辞），
双后端构建后复跑本 harness 87 格归零，再全回归与 tier 复核后 checkpoint。
