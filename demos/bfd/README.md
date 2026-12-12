# safd：Blood bfd 目标探针（asm fd 兼容最小原型）

safd 是对 Blood bfd（fd 兼容并行文件查找，v0.1.2）的目标探针：盘清 bfd 规格面后，用 SA 的 SLA 前端写 fd 兼容最小原型，经 LLVM 与 asm 双后端构建，与 bfd、fd 做三轮 293 格差分对拍与同窗性能对比。任务来源 muse 50994，缺陷修复 muse 51110。结论与读数见 RESULT.md。

## bfd 规格面（bfd.md，2026-12-13 抓取）

- 定位：安全 Blood 写的 fd 替代，零 unsafe、零 C；官方宣称 8 核 373,809 文件比 fd 10.5.2 快 1.55-2.40 倍、单线程快 1.52-2.10 倍，体积 1.66 MiB（Linux x86_64）。
- 支持：九类 -t（f/d/l/x/e/s/p/b/c）、-e、-d/--min-depth/--exact-depth、.fdignore/.ignore/.gitignore、--tracked、-S、--changed-within/--changed-before、-x/-X、-p、-F、-g、-0、-a，另探针钉死 --and、-C、-1、-l、-q/--has-results、--prune、--one-file-system、--strip-cwd-prefix。
- 限制：无 -o/--owner；smart case 仅 ASCII 折叠；-x 子进程顺序执行且输出走管道；-c 高亮匹配子串而非 LS_COLORS；深度超 256 警告跳过；Linux 需 glibc 2.34+。
- 退出码：0 正常；1 仅 -q 无命中、无根可搜或 --tracked 无仓；2 坏命令行。

## safd 原型

- safd.sla（SLA 加 C 平台垫片 platform.c/platform.sai），串行遍历，先全量 emit 再下降（对齐 bfd -j1 顺序与 max-results 选取）。
- 子集：正则/固定/ glob 模式与 smart case、-t/-e/-S/--changed 过滤、gitignore 族规则（require-git 语义）、--tracked 读 .git/index、-x/-X/-l 执行、--prune、--one-file-system、-p/-a/-0/-c/-q 输出整形。排除 --self-update。
- 已知差异：stderr 措辞短版（rc 与 stdout 一致）、version/help 为 safd 自有身份、-X 批量顺序与 bfd 并行顺序同属不确定（token 集一致）。

## 构建与复现

- 装真值：BFD_INSTALL_DIR=$PWD/bin sh install-bfd.sh（bfd 0.1.2）；fd 10.5.2 可选第二真值。
- 构建：python3 build.py llvm && python3 build.py asm（工具链路径默认 25027 布局，可用 SA_SLA/SA_NATIVE/CC 覆盖）。
- 差分：bash run-verify.sh（三轮探针同窗重跑 bfd 真值与 safd 双后端，输出 verify-out/diff-summary.txt 与 diff-detail.txt）。
- 性能：bench 记录见 bench.txt（probe-corpus 四格，四臂输出 sha 一致）。
