# sajq 段一第 2-3 步：计算数 + 优先级链 + select 泛化 + 运算符语义（muse 53354）

日期: 2026-12-14 16:14-16:40 CST，机器 25027
工作树: /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src
文件 md5: sajq.sla 6e9774d4, platform.c c5b9c36b, platform.sai adf9ac71, op-probes.py 6323a707

## 落地内容
- 计算数节点: type3 c=4（a=f64 位模式；c=2/3 已被 strs span 占用，故用 4，与首轮报告 c=2 的写法有别）。输出走 num_fmt，length 走清符号位，cmp 遇计算数走双精度比较。
- 优先级链: parse_comma -> parse_alt(//) -> parse_or -> parse_and -> parse_cmp（非结合，单算子）-> parse_add -> parse_mul -> parse_unary(-) -> parse_term。对象构造值仍为 term 管道（GT {a:1+2} 为语法错误，已探针钉死）。
- select 泛化: select(parse_filter)，逐真值输出输入；新增 not 内置。
- 运算符语义（全部 GT 探针钉死）: +（null 恒等/数/串/数组/对象浅合并）、-（数/数组差）、*（数/串重复截断、负->null、NaN->null/对象深合并）、/（数、串切分含空分隔符 UTF-8 切分、空串->[]）、%（int64 截断模、NaN->NaN）、比较六算子、and/or 左驱动短路、// 备选、一元负（-0 保号）。
- 生成器顺序: binop/cmp 为右操作数外层（jq 实测：(1,2)+(10,20) -> 11,12,21,22 即右外层配对）；and/or 左驱动短路（(true,false) and (1,2) 只出 3 个）。操作数生成器中途出错时已产出结果先配对输出再报 rc5（流式部分输出），pipe/select/alt/neg/objcons 同口径。
- 数值模型: 字面量间比较为十进制精确（cmp_number 重写为在位十进制比较，9007199254740993==9007199254740992 -> false）；涉计算数比较走双精度（0.1==(0.1+0) -> true，1e308*10==1.7976931348623157e308 -> false）；溢出为 inf（打印钳制 DBL_MAX），NaN 打印 null、排序低于一切数（含 NaN 自身：NaN<NaN 为 true、NaN==NaN 为 false）。
- 附带修复: 嵌套数组构造 childs 覆写（[[1],[2]] 原会段错误）；CLI 以 - 开头的过滤器（-5、-.a、-(0)）不再误报 usage，字母选项簇仍 rc2。

## 验收读数
- 双后端构建 RC=0（build-seg1g-llvm.log / build-seg1g-asm.log）。
- op-probes.py: 249 格 x 双后端 vs jq 1.7，fails=0（stdout 逐字节 + rc 零/非零类；含静默接受反例 {a:1+2}、1<2==true，误译反例生成器顺序/短路/部分输出，误拒反例 -5、select 泛化）。
- verify.py: 71 格 0 FAIL（asm）。
- tier-seg1.py: 234 格 MATCH 81 -> 107，RC-DIFF 11 -> 9（div-zero/mod-zero 转 MATCH），backend-divergent 无。基线为旧 sajq 二进制同套件读数。

## 下一步
段一第 4 步小步：切片 [a:b]、表达式下标、? 后缀、.. 递归、字符串插值、if/try。sajq 入 sci 仓 demos/bjq 段分支请 muse 裁定入仓时机（首个语义提交已具备：本轮运算符段）。
残差：safd xchunk E2BIG 行数仍待 muse 落地裁定（53337 已报）；EXPAND 暂停不变。
