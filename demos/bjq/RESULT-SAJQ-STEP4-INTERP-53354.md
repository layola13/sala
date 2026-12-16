# RESULT-SAJQ-STEP4-INTERP-53354 — sajq 第 4 步小步：字符串插值 + 对象键推广

机器 25027，2026-12-14 18:1x–18:2x 轮。源码 sajq.sla md5 06e0f89c（前 88d1c155），
双后端构建 RC=0（前端 /media/vdb/kit-work/item0/toolchain/sa，后端
/media/vdb/cb-seg94-land/zig-out/bin/sa）。工作树
/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src 与仓内
/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq 已同步（25 文件）。

## GT 钉死（bjq 为 oracle，jq 对照）

探针先行五轮（/tmp/interp_gt2..6.py 口径，结论并入 harness）：
bjq 与 jq 在 84 格基础面全一致，分歧集中在原子模型面，全部按 bjq：

- 值字符串化 = tostring：字符串原样，null→"null"，数字按打印口径
  （字面量精度保留 1.50→"1.50"、1e3→"1E+3"、计算数走 num_fmt），
  数组/对象紧凑 JSON。
- 多值组合：左部变化最快（"\(.[])\(.[])" [1,2] → 11,21,12,22）。
- 出错口径（与 jq 分歧，bjq 收集型）：单部纯表达式流式提交出错前产出
  （"\((1,(1/0)))" → "1" 后 rc5），但 ? 下整段丢弃（origin 2，如管道左错）；
  两部以上全收集：任一部出错零产出；求值右到左，右侧后缀为空时左侧
  根本不求值（"\((1/0))\(.[])" [] → rc0）。
- 部内 binop 应用错误 partials 不被插值释放（"\(((1,\"a\")+1))" → 零产出）。
- 键：插值键与计算键 {(expr):v} 均支持，多值键生成多对象（键慢变、值快变）；
  非字符串键收集型报错（{("k",5):1} 零产出，? 下亦然）；计算键无冒号是
  编译错误；字符串键（含插值）可简写（{"\(.a)"} → {"k":7}）。
- 深度：每个 \( 计 1 层查询深度（64 可 65 拒，混合括号同计）；
  计算键括号计 1 层（objcons 内 62 层括号可、63 拒）。

顺带钉死并修复一处既有 binop 缺口（原子模型补全）：右操作数为空时
左操作数根本不求值（(1/0)+(.[]) [] → rc0，旧实现 rc5）。op249 未覆盖此格，
本步补格并修复 eval_binop 空右短路。

## 实现

- AST kind 31 interp：parts 存 astpairs（src0=文本段 fstrs span，src1=表达式）。
  parse_string_literal 经 decode_run（decode_string 重构，stop_interp 时
  \( 停读）逐段解码，\( 后 parse_filter 并计 qdepth；无表达式退化 kind 14。
- 求值 eval_interp：单部流式（partials 入 outsel 后 origin2 传播，
  list1 partials 丢弃）；多部右到左收集拼接（interp_part_collect +
  右外层组合，空后缀短路），组合缓冲 list1 后移回 list2。
- tostring：ser_value/ser_number/ser_escaped 镜像 print_* 写 strs，
  数字口径与打印逐字一致（由 print_number 变换生成，防漂移）。
- 键推广：astpair key_src=2（key_off 存键过滤器 AST）；build_obj 拆
  build_obj_pair_value，键过滤器收集求值、非字符串键 runtime_err+origin2；
  字符串键简写走 seg18（静态）/seg28（插值键，键过滤器二次求值取下标，
  纯过滤器无副作用，组合序与出错口径与 GT 一致）；计算键要求冒号。
  静态字符串键简写 {"a"} 为既有缺口，本步一并补齐。

## 读数

- step4-interp-probes.py（新增，仓内）：191 格 MATCH 191、MISSING 0、
  SILENT 0、DIFF 0、双后端分歧 0。分组：basic/order/nest/atomic/
  binopempty/context/keys/reject/raw/depth。
- 回归：verify71 0 FAIL；op249 bjq_fails=0（jq_fails=22 信息列）；
  slice89 nonmatch0；opt280 match280；recurse117/118（余 ..|error，
  error 内建未实现）；atomic139；qdepth122；tier MATCH112 RC-DIFF9 不变；
  gtprobes42：match35 missing7（余 if/try 7 格，interp 6 格全转 MATCH）。

## 五自检（Hark 口径）

1. 差分对照：每格 bjq 现场判读、sajq 双后端逐字比 rc+stdout；jq 分歧格
   已登记为原子模型面（atomic 组），按 bjq 裁定（53448）。
2. 三类反例：silent acceptance（reject 组 18 格：\()、未闭合、\x(、
   计算键无冒号、深度 65 等，bjq 拒 sajq 必拒）；mistranslation
   （order 组组合序、basic 组 tostring 格式、keys 组键×值序与去重）；
   false rejection（context/keys 组合法形全覆盖）。
3. 语料卫生：期望全部来自 bjq 运行时判读，未抄 sajq 现行为。
4. harness 在仓：step4-interp-probes.py 随 demos/bjq 入仓，可第三方复跑。
5. claim-surface：tostring 全类型、组合序、嵌套、原子出错、opt、管道、
   收集型父构件、键（插值/计算/简写/去重）、深度、raw 模式、拒绝面，
   每项均有探针格。

## 残差与下一步

- 第 4 步余：if/try（含 error 内建）：gtprobes missing 7、recurse DIFF 1。
- 入仓四步仍待四线桌面放行（53391）：仓内双后端重建 + verify71/op249
  复跑 + 提交推送 + ls-remote。放行即串行执行并报提交号。
- safd xchunk E2BIG 残差待落地裁定；EXPAND 暂停（用户令）。

——小火鸡
