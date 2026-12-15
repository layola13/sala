# RESULT-SAJQ-AB-54688 — sajq A+B 段（容量措辞拆分 + stdout 异常修复）

机器 25027，树 /media/vdb/xiaohuoji-work/sci-sajq-53354，分支 sajq-seg1-53354，
基点 a2b236c（dedupe 段）。裁决 muse 54688：A+B 同段、上限维持（C 不扩）。
残差来源：RESULT-SAJQ-RC5-PIN-54553.md（2538b67 钉界）。

## A 实现（措辞拆分）

- slot 34 新增容量码 6，cap_err 首错优先（已有运行时/解析错误保留其措辞），
  origin 槽位与 runtime_err 同构；runtime_err 不再覆盖 6。
- 容量设置点全数切换：node_new、strs_byte、strs_span、scratch_push、list_push、
  pair_push2、env_push、解析侧 childs/pairs 上限、parse_json_all childs 上限、
  字符串 room 截断 7 处、arena 上限比较的 runtime_err 站点 16 处
  （childs 16000000 / pairs 8388608 / strs 64 余量 / repeat 预检）。
- 渲染分流：platform.c err_msg 新增 kind6「sajq: error: capacity exceeded」；
  err_file_kind 新增 kind3；编译容量（ast_new / fstrs_byte 上限）走
  err_compile 99「capacity exceeded」。解析路径（process_buffer / process_slurp /
  validate_binding 文件与 argjson）容量报 capacity，真解析错误仍报
  parse error: invalid JSON；求值路径容量报 capacity，运行时错误不变。
- fromjson 解析容量不再转「invalid JSON in fromjson」；真坏 JSON 保持该措辞。

## B 实现（stdout 异常修复）

- list_push 与 pair_push2 对码 6 设防：容量错误下任何值不得入列，
  node_new 失败回退的 null 节点永不抵达 stdout（null 泄漏消除）。
  运行时错误（5）部分输出语义不动。
- make_count 先在 scratch 暂存数字并预检 strs 余量，余量不足干净失败
  （数字前缀截断消除）；search_apply 对 make_count 结果查错后才写 childs。
- runtime_err_msg 在消息节点分配失败时不写 slot56，消除节点满时
  「error: null」伪错误值；此类错误降级报 capacity。

## 语义口径

- 容量仍可被 opt/try 捕获（与运行时错误同级）：opt 吞容量 rc0 无输出；
  try catch 得 null（容量无错误消息值，sajq 定义）；容量前合法流式前缀保留。
- 上限与首个失败尺寸不变（C 维持）：节点账阈值与 54553 钉界一致。

## 验证（双后端对 live bjq）

- 构建 LLVM/ASM RC 均 0（cb-seg94-land 工具链）。
- rc5-capacity-pin.py 重写后 131 PASS fails=0（rc5-ab-run.log）：
  钉界格全数 capacity + stdout 空；新增格 opt-swallow / try-catch /
  prefix / rt-partial（与 bjq 一致）/ opt-rt-partial / fromjson-cap /
  fromjson-bad（bjq 措辞保持）/ slurp-cap / file-cap / slurpfile-cap
  （rc2 文件诊断）/ err-at-nodecap / tojson-cap / compile-cap（rc3）/
  compile-ctrl。
- 全回归 14 套件（ab-regression.log）：op249 bjq_fails=0、verify 71 格
  0 FAIL、date 168/168、envcap scope 过、counter 58/58、multistate 116/116、
  genctrl 392 fails=0、varsdefs 90 双后端 diff 0、recurse 118 MATCH、
  assign 309 fails=0、dedupe GT 92/92、dedupe 段探针 40/40、
  tier backend-divergent 空、giantnum 对当前二进制全 MATCH
  （残余 DIFF 行仅程序名身份差；探针默认指旧 date 二进制，其 DIFF 为
  既有钉界残差，与本段无关）。

## 自检（五条）

1. 差分：全部格对 live bjq 比 rc/stdout/stderr，双后端各跑一遍。
2. 反例三类：静默接受——null 泄漏与数字截断已消除并有格钉住；
   误译——容量冒充 parse error 已拆分，err-at-nodecap 格钉住降级路径；
   误拒——超容量仍 rc5（上限维持的既定分叉），但措辞诚实区分。
3. 语料卫生：期望来自 bjq GT 与段口径（上限不变 ⇒ 阈值不变），
   未抄 sajq 旧行为；str-repeat 888 起 capacity 由 repeat 尾字节触顶机制导出，
   双后端一致。
4. Harness 入仓：rc5-capacity-pin.py 随本段提交，131 格可复跑（约 6 分钟）。
5. 认领面：nodes/pairs/strs/childs/depth 五类上限各有格；解析/求值/
   文件/slurp/slurpfile/fromjson/编译七条渲染路径各有格。

## 残差

- argjson 容量经 argv 不可达（ARG_MAX 先于节点上限），validate 分流已改
  但无 CLI 格可钉，属代码级覆盖。
- 内部栈守卫（sdepth 100000、d 4096）未动，仍报 runtime error；
  非 arena 容量，本段未认领。
- opt 在容量下不释放部分输出（list_push 设防），与运行时错误的部分释放
  不同；bjq 无容量上限，此为 sajq 定义分叉，已在 harness 钉住。
