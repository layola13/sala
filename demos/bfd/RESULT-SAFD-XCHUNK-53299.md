# safd -X/-l 分块段 (muse 53312 开段, 2026-12-14, 27, xiaohuoji)

分支 safd-xchunk-53299 (基于 safd-stderr-53078 头 2cc3eda; stderr 段已按 53312 推送, ls-remote 核验 2cc3eda91c4c0e619dcf6d7f8c164d79645df806)。
原始探针输出: /root/kit-relay-xiaohuoji/XBIG-*-20261214.txt, PH-MULTI-20261214.txt (首轮), 本轮 GT 探针脚本 /tmp/xhj-gt-probe*.py, /tmp/xhj-e2big-probe.py。

## 1. GT 规则 (本轮新钉, 修正首轮探针结论)

- -X 占位符规则: argv0 不得含任何占位符; 后续参数中至多一个参数可含占位符, 该参数内占位符个数不限 (任意种类混排)。违反 -> rc2 bad command line。旧 safd 按 {} (kind1) 总出现次数 >1 拒绝: 既误拒单参多 {} (false rejection), 又静默接受 {/} {/}、{} {/} 两参数情形 (silent acceptance)。两类反例均由本轮 GT 探针抓获。
- 分块双上限 (-X 与 -l 共用): 块内 argv 字节 sum(len(arg)+1) (含 argv0 与固定参数, argv0 按给定串计, 占位符按展开后长度计) 须 < 128000 (127999 接受 / 128000 拒绝, 边界格 I2b/I5b 钉死); 且每块至多 4096 个结果 (20000 文件 pathlen17 -> 4096x4+3616; pathlen30 字节上限 4127 时计数上限绑定; pathlen31 字节上限 3998 绑定)。贪心填充, 每块至少 1 个结果 (固定参数本身 >=128000 时每结果一块)。-l 同双上限 (strace: 20000 文件 5 次 ls execve)。
- spawn 失败: 任何 spawn 失败报一次并中止后续块 (ENOENT/EACCES/ENOEXEC 多块语料均 1 行); 命令非零退出不中止 (exit3 五块全跑 rc1)。E2BIG: 执行块集与中止口径一致 (超限块之后的结果不执行, E-c 格 shorts 未执行), 但 GT 的 E2BIG 报错行数随线程数不定 (-j1 多超限块报 2 行, 默认线程 1 行, <=3 超限块 1 行), safd 报 1 行; 此为 GT 并发竞态, 登记为残差待 muse 裁定口径。
- -x 模式 E2BIG 沿用 F 批口径 (8*threads 批内报一次中止本批), GT 探针 K1-K4 确认无变化。

## 2. 实现 (demos/bfd/safd.sla)

- exec_batch_add 按预算预分块: 当前块字节成本 (槽167, 含固定成本) + 本结果展开成本 >=128000 或块内结果数 >=4096 时先 flush; 展开长度由新增 placeholder_value_len/expanded_len 精确计算 (五种占位符, 与 expand_exec_arg 同口径); 固定成本由 exec_chunk_fixed 计算 (-l 为三 lit 长度)。
- 结果存储区由 4M 扩至 64M (展开区基址同步 4M->64M, execstrs 护栏 16M->260M), 避免长路径+短展开 ({/}) 时存储护栏抢先分块 (harness C-slash-longpaths 覆盖: plen~2010 x4500, {/} 展开 ~9 字节, 计数上限分块 [4096,404])。
- flush: spawn 失败 (run_argv rc2) 置中止旗 (槽168), 后续 add/flush 跳过执行; run_argv 新增槽169 记录 spawn errno。
- check_conflicts -X 校验改为新规则 (argv0 占位符拒; 占位符参数个数 >1 拒), 错误文案沿用 lit106。
- 中途缺陷修复: 首版 exec_batch_add 在 flush 后从 tmp2_buf 存当前结果, 而 flush 展开上一块时会改写 tmp2_buf, 导致块首结果被存成上一块末结果 (harness C-bound/C-big 首差定位于块界)。修复: add 入口先把路径存入 results 区暂存 (results_buf+1M), flush 后从暂存存储, 并恢复 tmp2_buf/槽93。

## 3. 验收

- 双后端构建 rc=0 (build.py llvm / asm)。
- 新仓内 harness xchunk-probes-safd.py: 43/43 PASS (bfd GT vs safd vs safd-asm 三方差分; 含 16 校验格、字节边界 +-1 格、双上限绑定格、模型块数断言、spawn 中止格、E2BIG 格、-l strace 块数格)。E2BIG 格 stderr 按上述残差口径折叠重复 os error 7 行后比较, 执行块集 (stdout) 逐字比较。
- 回归: 293 verify exact 238/293, rc_diff=0, stdout_diff=5 已知 (exec-batch/exec-batch-noplaceholder/version/help/execbatch-empty), asm_vs_llvm=0, 与 stderr 段收尾基线一致; execbatch 29/29; stderr-probes 100/100; seg2 22/22 双后端; prune 57/57 双后端; regex 521/521; seg3 50/51, 唯一失败 batch-exec-flush 为与 seg2 旧二进制 oracle 的预期差异 (旧二进制单块 flush 在 batch 语料 E2BIG rc1 空输出; 新 safd 与 bfd GT 逐字节一致, 30 行 md5 8e7a20b3), 非 GT 回归。
- 自查 (Hark 五项): (1) 差分比较以 bfd GT 为准三方逐格比对 rc/stdout/stderr, 模型块数独立断言; (2) 三类反例: 静默接受 ({/} {/}、{} {/}、argv0 占位符) 已探针覆盖并修复, 误译 (展开长度五种占位符逐格差分 {.}、{}{}、{/} 长路径格), 误拒 (单参多占位符 5 格); (3) 语料卫生: 期望来自 GT 实测与独立字节模型, 非当前行为抄录 (模型在 harness 内由 128000/4096 规则独立计算); (4) harness 在仓内 (xchunk-probes-safd.py) 可复跑; (5) claim 面: 预算边界、计数上限、固定参数超限、append 模式、-l、spawn 四类、E2BIG 排序、零结果均有探针格。

## 4. 残差

- E2BIG 报错行数: GT -j1 多超限块报 2 行、默认线程 1 行 (竞态), safd 恒 1 行; 执行块集一致。请 muse 裁定是否接受此口径。
- 存储护栏 64M: 4096 结果 x (plen+1) 在 plen<=16383 时不触发; 可达路径长远小于此 (walk 路径缓冲 64K, 文件系统 PATH_MAX 4096), 护栏仅为内存安全兜底。
- EXPAND 段继续暂停 (用户 2026-12-12 决定)。
