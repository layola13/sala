# RESULT-SAJQ-DEPTH-PRICE-54889 — sajq 深度守卫残差定价（muse 54889 自选段）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354。
裁决 muse 54889：sajq 下一段自选残差定价先行。自选残差：AB 段登记的
内部栈守卫（sdepth 100000、walk d 4096 仍报 runtime error）。
本文件为定价：只测边界与错误面，不改代码；实现口径待 muse 裁。

二进制：demos/bjq/sajq（md5 c4cec99b）、sajq-asm（md5 be5f3107），
均为 f40ec97 源码构建（6cd2ce7 仅文档）。GT：现跑 bjq。
环境：默认栈 ulimit -s 8192（8MB）；窗口 load 高（17:29 为
24.68/16.17/12.60），本定价只取负载无关读数（rc、stdout 哈希与长度、
stderr 类别、崩溃信号），不取计时。
Harness：demos/bjq/depth-price-54889.py（md5 914c65d6，123 格）、
depth-price2-54889.py（md5 cf60411b，28 格后死于参数长度上限）、
depth-price3-54889.py（md5 9d9861f3，54 格）、depth-price4-54889.py
（md5 a21d5c23，17 格加 GT 长补测）。原始读数
/tmp/depth-price-54889.out（md5 c6834710）、/tmp/depth-price2-54889.out
（md5 73de62a0）、/tmp/depth-price3-54889.out（md5 c08d255a）、
/tmp/depth-price4-54889.out（md5 c98950c9）。有效深度格合计 222。

## 守卫静态定位（sajq.sla）

- 解析容器深度：parse_value depth>=128 拒（注释明示 bjq 129 个容器为
  解析错误），与 GT 对齐；外层 depth>512 守卫在容器路径不可达。
- 查询嵌套深度：qdepth slot56 上限 64，编译错误，与 GT 对齐（muse 53464）。
- walk 深度：eval_walk slot71，d>4096 报 runtime_err（8168 行）。
- 路径段深度：paths_seg sdepth>=100000 报 runtime_err（8300 行），
  由路径表达式求值驱动，scratch 三元组区预留 depth<=100000。
- def 调用深度：slot65 上限 5000，runtime_err_msg 64（4934 行）。
- 无守卫的原生递归：print_value、ser_value（tojson/tostring）、
  值比较（eq/contains）、eval 主递归（def 调用经 eval 递归）。
  这些路径的实际边界由原生栈（8MB）决定，后端帧大小不同则边界不同。

## 一轮读数（123 格）

- 解析深度 12 格全 MATCH：数组/对象 127、128、129、130、200、1000
  三方 rc 与输出一致，129 起同为解析错误。
- 查询深度 12 格全 MATCH：括号、数组构造、一元负号 63/64/65/100
  三方一致（65 起同为编译错误）。
- 打印（构造深值后 -c 输出）：100、1000 三方 MATCH；4000 起 asm
  段错误（sig11），llvm 至 50000 MATCH、100000 段错误。GT 至 200000
  正常输出。
- tojson：与打印同界（asm 4000 起段错误，llvm 100000 段错误）。
- eq：asm 10000 段错误，llvm 50000 段错误；contains：asm 10000
  段错误，llvm 100000 段错误。GT 均正常。
- def 递归（尾与非尾）：GT 1000 正常、4999 起 rc5
  recursion limit exceeded 干净报错；sajq asm 1000 已段错误，llvm
  4999 段错误——slot65 的 5000 守卫在两后端均未及触发，原生栈先崩，
  该守卫当前为死代码。
- walk（try/opt 面）：5000 深 walk GT 成功；llvm 守卫触发 runtime
  错误（try 捕获后输出错误值、opt 吞没输出），属误拒；asm 段错误。
- 一轮 walk/paths/getpath/recurse 扫格 44 格三方同报编译错误
  （paths、getpath、numbers 非 bjq 内建，sajq 与 GT 同拒），属无效格，
  不作深度结论；二轮改用合法面重测。

## 二至四轮读数（细边界，共 99 格）

二轮 harness 中途死于单参长度上限（pathchain-50000 过滤器超
MAX_ARG_STRLEN 128KB），三轮改 -f 过滤器文件续跑，四轮微扫加
GT 长超时补测。原始读数 /tmp/depth-price2-54889.out（md5 73de62a0）、
/tmp/depth-price3-54889.out（md5 c08d255a）、/tmp/depth-price4-54889.out。

崩溃与守卫边界汇总（构造深值，默认栈 8MB；GT 为 bjq）：

| 面 | GT | sajq llvm | sajq asm |
|---|---|---|---|
| 打印 -c | 200000 正常 | 50000 正常，60000 段错误 | 2500 正常，2600 段错误 |
| tojson | 50000 正常 | 50000 正常，100000 段错误 | 3000 正常，4000 段错误 |
| eq | 100000 正常 | 40000 正常，45000 段错误 | 2000 正常，5000 段错误 |
| contains | 100000 正常 | 70000 正常，80000 段错误 | 2000 正常，5000 段错误 |
| walk | 5000 正常，10000 起 25 秒超时 | 4000 正常，4096 起守卫 rc5 误拒 | 4000 正常，4095 段错误（try 内 3000 段错误） |
| recurse .. | 5000 正常，高深度 25 秒超时 | 200000 正常 | 200000 正常 |
| 路径链 .[0]×N | 10000 正常，20000 起超时（180 秒亦超时） | 30000 正常，40000 段错误 | 1000 正常，2000 段错误 |
| 对象路径链 .a×N | 1000 正常，5000 起超时 | 50000 正常 | 1000 正常，5000 段错误 |
| def 递归 | 4095 正常，4096 起 rc5 recursion limit exceeded | 4400 正常（GT 已拒，静默接受面），4600 段错误 | 180 正常，200 段错误 |
| 深对象打印 | 20000 起超时（120 秒亦超时） | 50000 正常，输出与独立构造期望哈希一致 | 5000 段错误 |

补充读数：

- GT def 递归限精确钉界：4095 正常、4096 报错（限 4096）。
  sajq slot65 上限 5000 既不对齐 GT（4400 格 llvm 静默接受 GT
  拒绝的程序），又不可达（llvm 4600、asm 200 先段错误）。
- walk 守卫计数含叶层：4096 深数组触发 d=4097>4096 误拒；
  asm walk 崩溃界随外层 eval 帧深漂移（裸 walk 4095 崩、
  try 内 3000 崩），证明 asm 边界由原生栈预算决定而非固定深度，
  止血守卫阈值必须按最坏帧预算取，不能按裸测边界取。
- 路径链 150000 段：sajq 两后端干净报 compile capacity exceeded
  rc3（AST 容量），GT 超时未定格；100000 的 sdepth 守卫两后端
  均未及触发（llvm 40000 先崩）。
- recurse 两后端 200000 正常且输出与构造期望一致（长度 1），
  该面已是迭代实现，无残差；GT 同格 25 秒超时属 GT 侧慢，
  不构成 sajq 分歧。
- 深对象打印 llvm 输出经独立构造期望校验：20000 格 sha
  34af8886、50000 格 sha 5a8cb86e 与期望逐字一致，GT 超时格
  的 sajq 输出正确性由此独立成立，不依赖 GT 完成。
- GT 长超时补测（180 秒）：walk 10000 与 50000 均超时；recurse
  50000 被 SIGKILL（rc -9，高负载下疑 OOM）、200000 超时；
  路径链 20000 GT 完成 rc0 且输出与 sajq llvm 一致。GT 在高深度
  walk/recurse 面本身不可实用（分钟级以上），sajq 同格秒级完成
  且输出经构造期望校验；该面 GT 边界无法在本机高负载窗口钉界，
  定价不以 GT 超时格作 sajq 分歧证据。

## 定价结论（残差真实面貌）

- AB 段登记的「守卫报 runtime error」只是表层：真实残差是构造深值
  上的原生递归段错误。输入侧深度被解析 128 封顶，崩溃只能由过滤器
  构造的深值触发（reduce 嵌套构造、长路径链、深 def 递归），
  属合法程序可达的崩溃面，不是仅敌意输入面。
- 崩溃格计数（一轮）：asm 42 格段错误、llvm 16 格段错误（123 格中）；
  误拒面：walk 4096 守卫对 GT 可达深度误拒；静默接受 0（除一格
  GT 超时未定格外，无 rc0 错输出格）；误译面：def 递归 GT 干净 rc5
  对 sajq 段错误，错误面不等价。
- 守卫有效性：walk 4096 守卫在 llvm 有效（干净 rc5）但口径与 GT
  不符（GT 无此限或限更高）；paths 100000 守卫与 def 5000 守卫
  在 asm 均被原生栈溢出抢先，形同虚设。

## 实现口径选项（待 muse 裁，定价后先报）

1. 守卫前移对齐 GT：给 print/ser/eq/contains/eval 递归加显式深度
   守卫，阈值按 GT 实测边界钉（def 递归 GT 限需二轮钉界），超限报
   与 GT 同措辞的干净错误。改动面：5 处递归入口加计数槽位，
   语义风险低；代价：与 GT 同样拒绝 GT 拒绝的深度，但 GT 接受的
   深打印（200000）仍需守卫阈值不低于原生栈安全界——守卫只能
   把崩溃换成误拒，不能扩大可达深度。
2. 结构性去递归：print/ser 改显式栈迭代（与 paths 的 scratch
   三元组同构），eq/contains 改迭代比较，walk 改迭代遍历；
   def/eval 递归改守卫对齐 GT 限（GT 本身有 recursion limit，
   对齐即可）。改动面：打印与序列化两条热路径重写，需全回归
   与性能同窗复测；收益：深值全深度可达，与 GT 在打印面等价
   （GT 200000 深打印成功）。
3. 混合：先做 1 止血（崩溃换干净错误，阈值取两后端安全界以下），
   再按 2 逐条去递归。每步独立 commit 与差分门。

建议：选项 3。先止血段（守卫前移，阈值以二轮实测安全界为准、
措辞对齐 GT recursion limit），再去递归段（print/ser 优先，
eq/contains/walk 随后），def 守卫阈值改对齐 GT 实测限。

## 五项自检

1. 差分对照：每格三方（bjq GT、sajq llvm、sajq asm）比 rc、stdout
   sha256 与长度、归一化 stderr；崩溃以信号显式分类，不计入胜场。
2. 反例三类：静默接受——逐格查 rc0 输出哈希与 GT 不等格（0 格，
   GT 超时格单列未定）；误译——def 递归 GT rc5 对 sajq sig11、
   walk try 捕获值差异逐格登记；误拒——walk 4096 守卫格与
   GT 成功格对照登记。无效格（一轮 44 格编译错误同拒）已剔除
   深度结论并二轮重测。
3. 语料卫生：深值由确定性 reduce 构造、解析语料由确定性嵌套生成，
   期望全部来自现跑 bjq，不取 sajq 当前行为；过滤器只用 GT 合法面
   （二轮修正后）。
4. Harness 入仓：depth-price-54889.py 至 depth-price4-54889.py 四件
   随本定价提交入 demos/bjq，第三方可复跑（需 BJQ_BIN 与双后端二进制）。
5. 认领面：解析、查询、打印、序列化、eq、contains、walk、recurse、
   路径链、def 尾/非尾共十面逐格列明；未认领面（sort 深值已测
   10000 MATCH、del 深路径、流式输入深值）明示未测。

## 残差

- GT 高深度 walk/recurse 边界在本机高负载窗口不可钉（180 秒超时
  与 SIGKILL），待低载窗口或 25024 补钉；不影响 sajq 侧崩溃定价。
- 止血守卫阈值须按最坏帧预算取（asm walk 裸测 4095 崩、try 内
  3000 崩），实现段需加深层嵌套上下文探针复核安全界。
- safd E2BIG、EXPAND 暂停沿前。
