# sajq 第二段步5 数值/字符串/格式内建（muse 53701）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
地面真值 bjq 0.1.1（/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq），期望全部现跑 bjq，不抄 sajq 行为。

## 范围与 GT 钉死（三轮）

探针 seg2-step5-gtprobes.py / seg2-step5-gt2.py / seg2-step5-gt3.py，钉死口径：

- 数学面只有 floor/ceil/round；sqrt/pow/log/log2/log10/exp/exp2/exp10/fabs/trunc/三角函数在 bjq 均为编译拒绝 rc3（a name that is not a builtin），sajq 同等拒绝，不静默接受。
- 错误消息逐类型钉死并复现 bjq 怪癖：ceil 沿用 "has no floor"、endswith 沿用 "has no prefix"、@tsv 沿用 csv 措辞（is not valid in a csv row / cannot be csv-formatted, only array）、@sh 用 "can not be escaped for shell"。
- 参数先求值：参数求值错误与参数类型错误都优先于输入类型错误；参数生成器多输出逐个应用、空流无输出、任一应用报错整段丢弃（收集语义，与 has/contains 同构）。
- join 对对象迭代其值（顺序为插入序）；join 元素 null 渲染为空、布尔渲染 true/false、数字按字面量十进制渲染（1e21 渲染 1E+21、1.50 保留）。
- ltrimstr/rtrimstr 对非字符串输入原样返回（参数非字符串仍报错）；startswith/endswith 输入非字符串报错。
- tonumber 保十进制字面量：接受可选符号、.5、5.、前导零、指数，以及大小写不敏感的 inf/infinity/nan 词形；周围空白仅 JSON 四种（空格/制表/换行/回车，VT/FF 拒绝）；其余一律 "a string that is not a number"。
- 指数范围模型（decNumber 口径，ser_number/print_number/cmp_number 三处统一）：调整指数 adj 大于 999999999 溢出为无穷（打印钳制 1.7976931348623157e+308、比较按无穷）；adj 小于 -1147483646 下溢为 0E-1147483646（比较等于零）；零系数指数钳制 [-1147483646, 999999999]，零打印在 [-6,0] 外用 0E 形式。指数累加饱和 2147483648，顺带修复旧 print_number 巨负指数零填充死循环。
- @base64d：填充符出现即结束并忽略余文；单数据字节后填充或收尾报 trailing base64 byte found；非法字符报 string is not valid base64 data；解码字节按 maximal-subpart 有损 UTF-8 转字符串（截断/过长/代理/越界序列逐格钉死）。
- @uri 未保留集仅 A-Za-z0-9 与 ~ . - _，其余 %XX 大写十六进制；@html 五实体含 &apos;；@sh 单引号包裹、内部单引号走 '\'' 序列，非数组输入按单元素处理。
- explode 按码点（含组合字符逐码点）；implode 数字向零截断、NaN 与越界/代理码点一律 U+FFFD。
- fromjson 复用 JSON 解析器（容器深度上限 128 与主输入一致），失败报 invalid JSON in fromjson，尾随非空白拒绝；解析出的数字保持字面量渲染。
- def 可遮蔽新内建（def floor / def split(x) 均按 def 优先）；裸名带括号、split 零参/双参均为编译拒绝 rc3，与 bjq 一致。

## 实施

- sajq.sla：新增 AST kind 98-110（floor/ceil/round、tostring、tonumber、ascii 大小写、explode、implode、tojson、fromjson、@ 格式、split、join、startswith/endswith、ltrimstr/rtrimstr），parse_term_atom 新增 @ 格式与裸名/带参名分发，builtin_call 新增五名；eval_step5_zero / eval_step5_arg（收集语义）及 s5_* 辅助（base64 编解码、有损 UTF-8、uri/html/csv/tsv/sh 渲染、tonumber 语法扫描、fromjson 输入槽位切换与数字源回填）；ser_number 与 print_number 统一指数范围模型。
- platform.c：num_unop（floor/ceil/round，C round 半远离零）；fmt_err_msg 新增错误码 35-56；cmp_number/dec_parse 统一指数范围（溢出按无穷、下溢按零、指数饱和）。
- platform.sai：num_unop 外部声明。build.py：链接补 -lm。
- 修复一处自有缺陷：无穷位模式常量初版误写为 NaN 位模式（9221120237041090560），已改为 9218868437227405312 并复测。

## 读数（最终二进制，双后端）

- seg2-step5-probes.py：655 格 fails=0（rc 与 stdout 与 bjq 逐格一致；stderr_diffs=182 为顶层通用措辞，try/catch 消息在格内钉死），后端分歧 0。
- seg2-step5-extra.py 反例扫查：94 格 fails=0（NaN/无穷元素渲染、深嵌套 fromjson、长字符串、遮蔽、组合路径、assign/update/walk/map/sort_by 等组合面）。
- 全回归全绿：verify 71 格 0 FAIL、op 249、slice 89、opt 280、recurse 118、atomic 139、qdepth 122、interp 191、iftry 256、gtprobes 42、varsdefs 90、genctrl 392、core 424、assign 309、assign-extra 20，后端分歧 0。
- tier 234 格：MATCH 182 到 209、MISSING 48 到 22、RC-DIFF 4 到 3（tonumber-err 已转 MATCH）。剩余非 MATCH 全部在步6 正则族（9 格）与步7 CLI flags（16 格），与 53701 顺序一致。

## 五项自检

1. 差分对比：验收与反例探针期望全部现跑 bjq 产生，sajq 双后端逐格比 rc/stdout；tier 同口径。
2. 三类反例：静默接受（sqrt 等数学名、未知格式、arity 错、@csv 非数组、base64d 非法字符）均拒绝且 rc 对齐；误译（指数范围、join 对象迭代、ltrim 非字符串直通、base64d 填充后忽略余文、有损 UTF-8 粒度）逐格钉死；误拒（tonumber 词形与 .5/5.、fromjson 尾随空白、def 遮蔽、格式后缀与 ? 后缀）均有正例格。
3. 语料卫生：GT 三轮探针只读 bjq 输出定口径，验收格期望现跑生成，未把 sajq 现行为抄入基线；两格自有探针输入写错（fromjson 对象格、csv 计算格）在 GT 轮已识别并在验收格修正。
4. 仓内 harness：seg2-step5-gtprobes.py、seg2-step5-gt2.py、seg2-step5-gt3.py、seg2-step5-probes.py、seg2-step5-extra.py 均在 demos/bjq，可第三方复现（BJQ_BIN 可覆盖）。
5. 认领面清单：floor/ceil/round、tostring/tonumber、ascii_downcase/ascii_upcase、split/join、startswith/endswith、ltrimstr/rtrimstr、explode/implode、tojson/fromjson、@text/@json/@csv/@tsv/@base64/@base64d/@uri/@html/@sh 每项均有正例、类型错、参数错与组合格；bjq 不认领的数学名有拒绝格。

## 残差与下一步

- 步6 正则族（test/match/capture/sub/gsub/scan/splits 与 flags/命名组）、步7 CLI flags（-j/-S/-s/-R/-n/-e/-M/--raw-output0/--arg/--argjson/--args/--jsonargs 等）为 tier 剩余 25 格非 MATCH，按 53701 顺序推进。
- 入仓推送仍待 53391 放行，本段仅本地 checkpoint 提交。
- 其余待裁不变：?// 认领面、safd E2BIG、EXPAND 暂停。
