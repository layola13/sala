# sajq 段一 f64 小探针结果（muse 53354）

日期: 2026-12-14 16:08-16:16 CST，机器 25027
探针源码: /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/probe_f64.sla（+ probe_main.c, build_probe.py）
构建口径: 与 sajq build.py 相同（frontend sa sla build -> export 标记 -> llvm build-obj / asm build-asm --asm-opt=off -> cc 链接）

## 探针格（9 格，位掩码）

bit0 add-exact: 0.1+0.2 == 0.30000000000000004
bit1 muldiv: 7.5/2.5==3.0, 2.5*4.0==10.0, 7.5-2.5==5.0
bit2 cmp: 1.5<2.5, -0.0==0.0, 3.0>=3.0
bit3 neg: -2.5+2.5==0.0
bit4 u64-to-f64: (9007199254740993 as f64) == 9007199254740992.0
bit5 f64-to-i64: 5.9->5, -5.9->-5（截断）
bit6 bitcast-out: store f64 1.0 -> load u64 == 0x3FF0000000000000
bit7 bitcast-in: store u64 0x400C000000000000 -> load f64 == 3.5 且往返位精确
bit8 big-exp: 1e100*10.0 == 1e101

## 读数

LLVM 后端: mask=511，9/9 PASS，diag 往返位 4615063718147915776 == 0x400C000000000000 精确。
asm 后端: mask=271，bit0/1/2/3/8 PASS（f64 四则/比较/取负/大指数可用），bit4/5/6/7 FAIL（u64->f64 转换、f64->i64 转换、f64 store/load 位模式全坏，diag 读数 161706 为垃圾值）。

## 判定

选项 A（SLA 原生 f64 全程）双后端不等价：asm 后端 f64 转换与 f64 存取位模式不可用，计算数无法进出 u64 arena 槽，% 亦需 f64->i64。
采用选项 B 精化：f64 值以 u64 位模式在 SLA 内搬运，全部 double 运算进 platform.c extern：
num_parse(span->bits, strtod)、num_fmt(bits->jq 风格最短往返, 非有限返回 -1 待 GT 口径)、
num_binop(+ - * /)、num_cmp、num_mod（int64 截断模，LLONG_MIN%-1 守卫）、num_to_i64（钳制）、num_from_i64。
SLA 侧纯 u64，双后端构造性一致。asm 后端 f64 转换/存取缺陷单独报 muse（工具链面，非 sajq 段一阻塞项）。

## 段一第一步已落（工作树 /media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src）

platform.c 追加上述 7 个 extern（num_fmt 复用既有最短往返数字提取逻辑），platform.sai 追加声明。
双后端构建 RC=0；verify.py 71 格 asm 0 FAIL、llvm 0 FAIL（日志 verify-seg1-base.log / verify-seg1-llvm.log），extern 尚未被 SLA 调用，基线无回归。

## 下一步

1) 计算数节点形态: number 节点 c=2 表示 a 为 f64 位模式；输出走 num_fmt 入 strs；cmp_values 遇计算数走 num_cmp。
2) 优先级链 parse_alt/or/and/cmp/add/mul/unary 插入 comma 与 term 之间 + select 泛化（退役 parse_cond 窄条件），同批保 verify 71 与 tier 234 不回归。
3) 运算符语义逐项 GT 探针（类型矩阵/生成器组合/错误格），div-zero/mod-zero 转 rc=5。
4) 切片/表达式下标/?/../插值/if/try 分小步；sajq 随首个语义提交入 sci 仓 demos/bjq 段分支。
