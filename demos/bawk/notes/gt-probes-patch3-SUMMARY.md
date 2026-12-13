# GT bawk 歧义探针 patch3 结论（25027, bawk 0.1.1）

脚本: gt_probe_patch3.py (162例), gt_probe_patch3b.py (70), gt_probe_patch3c.py (23), gt_probe_patch3d.py (10)
原始结果: results.json / results-b.json / results-c.json / results-d.json, run*.log
默认 locale: LC_CTYPE=C.UTF-8, 其余 POSIX; 对照 LC_ALL=C。

## 1 printf
模型: 格式串先全量校验再输出; 末尾不完整 % 按字面输出; 坏转换/缺参为致命 rc2 且零部分输出。
- "%5"(无参/有参1) rc0 out=b'%5'; "%",1 rc0 b'%'; sprintf 同。
- "%5d"无参 rc2 stderr=b'bawk: not enough args in printf\n' out=b''; "a%5d"无参同样零输出(不先打a)。
- "x%q",1 rc2 out=b'' err=b'bawk: warning: weird printf conversion\nbawk: bad printf format\n' (无部分输出)。
- "x%2$d",10 rc2 err=weird + b"bawk: '$' not permitted in awk formats\n"。
- "%q %2$d" 与 "%2$d %q": 均先打2条 weird warning(每个怪转换一条), 再按第一个致命错误定性: 前者 bad printf format, 后者 '$' not permitted。%q无参也是先 bad format(格式校验优先于缺参)。
- "%_d",5 rc2 weird+bad; "%'d",1234567 rc0 out=b'1234567' err仅1条weird warning(' 被忽略, POSIX无分组)。
- "%%" rc0 b'%'; "%-5%"/"%05%"/"%.3%"/"%5%" 均 rc2 weird+bad(带flag/width/prec的%%非法)。
- "%5c","" out=b'    '(4空格, len4); "%1c","" b''; "%2c","" b' '; "%-5c","" 4空格; "%5c",65 b'    A'; "%c","" b''; "%c","AB" b'A'。模型:%c空串占0字符, 填充=width-1。
- %c 数值: 默认(C.UTF-8)按 Unicode 码点 UTF-8 编码, 非法码点->U+FFFD; LC_ALL=C 取低字节(v&0xFF)。
  256: 默认 c4 80 / C: 00; -1: 默认 ef bf bd / C: ff; 8364: 默认 e2 82 ac / C: ac; 128512: 默认 f0 9f 98 80 / C: 00; 0: 两者 00。
- %d 整数转换(64位): "%+d",2^63 -> +9223372036854775808; "%d",1e20 -> 9223372036854775807; 9.3e18->9300000000000000000; 1.8e19->18000000000000000000; 1.9e19/2e19/2^64->9223372036854775807; -1e20/-9.5e18->-9223372036854775808。模型:v<INT64_MIN钳INT64_MIN; INT64_MAX<v<2^64 时按uint64精确十进制打印; v>=2^64 钳INT64_MAX。
- "%u",-1.5 -> 18446744073709551615(截断-1后uint64重解释); "%u",1e20->UINT64_MAX; "%u",-2^63->9223372036854775808; "%x",-1 -> ffffffffffffffff; "%x",1e20->ffffffffffffffff。
- "%d",sqrt(-1) rc0 out=b'0' err=b'bawk: warning: sqrt argument out of domain\n'; "%f"同 -> nan。NaN转%d为0, 且不影响后续参数("%d %d",sqrt(-1),5 -> '0 5')。

## 2 坏输出路径
模型: 打开失败非致命, 每次print都重试并重复报错, 程序继续, 终局rc=2(除非exit覆盖)。
- 两次 print>" /nonexist-dir-xyz/f": stdout b'mid\ndone\n', stderr两条 b"bawk: can't open file /nonexist-dir-xyz/f (No such file or directory)\n", rc2。
- 坏路径后 exit 5 -> rc5; END{exit 7} -> rc7; 无exit时END照常运行(2d.01 END打印, rc2)。
- print>"adir"(目录): err=b'bawk: can't open file adir (Is a directory)\n' rc2, 后续done照常。
- close("/nonexist-dir-xyz/f") 独立调用 rc0 返回-1无stderr; 失败print后close仍-1(rc2来自print)。close("adir")同-1。

## 3 operand缺失
模型: 缺失operand致命: 立即停止, 后续operand不处理, END不运行, rc2; BEGIN照常。
- missing,existing: out=b'' rc2 err=b"bawk: can't open file missing.txt (No such file or directory)\n"
- existing,missing: out=b'E1\nE2\n' 后报错rc2; END版同样无END。
- e1,missing,e2: 只出A1, e2的B1不出。
- 仅missing带BEGIN: B打印后报错, 无END。

## 4 stdin预读时序
模型: 程序需要stdin输入(主规则或stdin getline)时, BEGIN执行前先把stdin读到EOF全量预读; 不需要stdin时不预读、立即执行并退出。system()/管道子进程stdin恒为/dev/null式EOF(读不到bawk的stdin)。
- (sleep1;echo hi)|bawk 'BEGIN{print "b"}': b在0.005s输出, 进程不等待stdin(BEGIN-only)。
- BEGIN{print "b";getline x;print x} 慢管道: b与hi均在1.003s(喂入+EOF后)才出 -> BEGIN前预读至EOF。
- BEGIN{print "b"}{print} 同样b延迟到1.009s。
- BEGIN{system("cat");getline x;print x} 输入hi: out仅b'hi\n'(cat无输出, getline得hi, r=0 g=1)。
- BEGIN{system("head -c 2");getline x} 输入hello: head无输出, x=hello全文。
- 560KB输入 system("cat>sysout"): sysout 0字节, getline得首行L00000。
- BEGIN{system("cat")} stdin立即可用hi: cat仍无输出 rc0; 慢管道下system cat立即返回(0.002s)不等待 -> 子进程stdin非bawk stdin。
- "cat"|getline x 得空串。getline x<"-"可读stdin得hi。

## 5 do-while
模型: do体与while之间须有语句终止符(换行或分号), 空格直连非法。
- do print 1\nwhile(0) 合法 rc0 out1(BEGIN内与主规则内均可)。
- do {print 1} while(0) 合法; do {print 1}\nwhile(0) 合法; do print 1; while(0) 合法; do print 1;; while(0) 合法(多余空语句容忍)。
- do print 1 while(0)(同行空格) rc2 syntax error illegal statement。

## 6 换行续行
模型: 换行是语句终止符; 仅逗号后、if条件后、{后、do体后、else前、反斜杠续行允许跨行; 二元运算符后换行不续行(括号内亦然)。
- print 1+\n2 rc2; x=(1+\n2) rc2; print (1+\n2) rc2; print (1\n+2) rc2 expected ')'; print "a"\n"b" rc2。
- print 1,\n2 合法 out'1 2'; print 1,\n2,\n3 合法。
- print 1 #c\n+2 rc0 out仅1(+2为独立表达式语句); print 1\n+2 out1; x=1\n+2 后x=1。
- if(1)\nprint 1 合法; if(1) print 1\nelse print 2 合法(else可跨行绑定)。
- print 1+\\\n2(反斜杠) 合法 out3。

## 7 语法错误行号
模型: "illegal statement"类错误报出错语句的起始行(非最终失败token所在行); 词法错误报token行; "expected ')'"报冒犯token行。-f时后缀 source file <名>, -f - 时 source file -; 命令行程序无后缀。格式: bawk: syntax error at source line N[ source file F]: syntax error: <msg>
- "BEGIN{\nprint 1\nx =\n}\n" 报line3(x=语句行), 非}的line4。
- "BEGIN{\nprint 1\nprint (1,2),3\n}\n" 报line3。
- "x\n=\n}" 报line3(=另起语句行); "print 1 +\n2" 报line2; "print (\n1,2)" 报line2; "x = 1 +\n}" 报line3。
- 空行/注释行如实计数: 前置2行注释时x=报line5; BEGIN后2空行x=报line4。
- -f文件: 同上行号 + source file prog.awk; stdin程序(bawk -f -): line3 source file -。
- "@" 报line4 unexpected character; 未终止字符串报其起始line2 non-terminated string; print (1\n+2) 报line2 expected ')'。

## 8 fflush/close名字
模型: "", "-", "/dev/stdout", "/dev/stderr" 是预打开的特殊流(fflush恒0, close恒-1且关不掉); 其余名字是普通文件, 未打开fflush/close=-1, 打开后fflush=0/close=0, 二次close=-1。
- fflush: ""0, "-"0, "/dev/stdout"0, "/dev/stderr"0, "/dev/null"-1, "/dev/fd/1"-1, "never-opened"-1, 无参fflush()0。
- close: "-" -1, "/dev/stdout"-1, "/dev/stderr"-1(打印到它们之后仍-1, 且后续输出照常); "/dev/null"未打开-1。
- print>"-" 去stdout(不建文件); >"/dev/stderr"去stderr; >"/dev/stdout"去stdout。
- print>"/dev/null"后 fflush=0 close=0; >"/dev/fd/1"后 fflush=0 且x到stdout; 普通out.txt fflush0 close0 二次close-1。

## 9 NR/FNR/NF赋值
模型: 数值赋值给NR/FNR时立即截断为整数; 字符串赋值保留字符串值(打印原样, 数值运算按strtod不截断), 记录递增时截断+1。NF赋值取数值截断, 负数/超范围致命rc2且END不运行。
- BEGIN NR=1.5 -> print NR=1, NR+0=1, NR+1=2; NR=-1->-1; NR=0->0; FNR=2.7->2。
- NR="3.9" -> print NR=3.9, NR+0=3.9, NR+1=4.9; 记录中赋"3.9"后下一条NR=4,再下一条5。FNR="2.7"同理(FNR+0=2.7)。
- NR==1{NR=1.5} 三条记录NR/FNR: 1/1,2/2,3/3; NR=-1: -1/1,0/2,-1/3(NR回到1再次触发); FNR=2.7: FNR序列2,3,4。
- NF=-1: rc2 err=b'bawk: NF set to negative or out of range value\n' 致命中断(BEGIN中亦然, END不运行); NF=1e20同致命。NF=1.5->NF=1 $0=[a]; NF=2.7->2 [a b]; NF=0->[ ]; NF="x" rc0 print NF=x(字符串值保留) $0=[]。

## 10 split第二参
模型: 第二参必须是裸数组名标识符; 字面量给专用语义错误, 复合表达式给通用期望')'错误, 均rc2语法错误(程序不运行)。
- split("x",a[1]) rc2 err=b"bawk: syntax error at source line 1: syntax error: expected ')', bailing out\n"; a+1、a[1][2]同。
- split("x",5) 与 split("x","a") rc2 err=b'bawk: syntax error at source line 1: syntax error: second argument of split must be an array name\n'
- split("x",a): n=1 length(a)=1 a[1]=x (1 in a)=1; split("a b",a): n=2。
- a=5后split("x",a): 运行时 rc2 err=b"bawk: can't use scalar a as an array\n"

## 11 exit
模型: rc = 截断取整后的数值 mod 256(负数按补码低字节); 字符串按数值转换, 非数值串为0。
- exit -1->255; 1.5->1; 256->0; "3"->3; (0-2)->254; 300->44; "x"->0; 1e2->100; -1.5->255。

## 12 getline EOF
模型: EOF时getline返回0且目标变量/$0/NF保持不变; 打开失败返回-1且变量保留, 无stderr, rc0。
- in1="only\n": while((getline x<"in1.txt")>0){} 后 x=[only]; 仪器版 final g=0 x=[only]。
- x="keep"; getline x<"missing": g=-1 x=[keep]。
- getline<"in1.txt"两次: $0两次均为only; 仪器版 g1=1 NF=1, g2=0 $0=[only] NF=1不变。

## 13 FS坏正则
模型: FS正则懒编译: 仅当真正需要分字段(NF/$i)时才编译, 坏正则致命rc2且END不运行; 单独"["是字面量合法。split的坏正则在调用时同样致命。
- FS="a[" 输入x/a[x/[a: 主规则print NF时均 rc2 err=b'bawk: nonterminated character class\n' out=b''。
- FS="a[" + {print}/{print $0}/{print length($0)}: rc0正常输出(不触发分字段); BEGIN{FS="a[";print "ok"} rc0; 带END无主规则时END照常。
- split("axb",a,"["): rc0 n=1 a[1]=axb; FS="[" 输入a[b: NF=2。
- split("axb",a,"a["): rc2 nonterminated character class。
- FS="\\" (单反斜杠正则): a\b -> NF=2 [a][b]; a\\b(双反斜杠) NF=3; x NF=1。

## 14 赋值求值序
模型: 数组赋值先求下标(LHS)再求RHS, 严格左到右; 链式赋值右结合但各下标按出现顺序求值。
- g(){c++;return c} a[g()]=g(): 结果 a[1]=2(下标先得1, 值后得2); 连做两次得 1->2, 3->4。
- a[g()]=b[g()]: a[1]="" b[2]被读(下标1先, RHS下标2后)。a[i++]=i++: a[0]=1 i=2。
- $1=$2="z" 输入a b: $0='z z'; $2=$1="z" 同。a[1]=b[1]=5: 5 5。x=y=3: 3 3。

## 15 in优先级
模型: in优先级低于 !、+、字符串连接; in表达式是受限主表达式, 与==等组合须加括号; 区间模式中 in 与逗号的结合使 NR in a, NR==3 可不加括号作区间。
- a[1]=1: (!1 in a)=0; 判别例 a[0]=1,a[1]=1: (!1 in a)=1 = ((!1) in a), 而 !(1 in a)=0 -> !先于in。
- (1+2 in a): a[2]=1时0, a[3]=1时1 -> (1+2) in a, +先于in。
- ("a" "b" in a): a["b"]=1时0, a["ab"]=1时1 -> 连接先于in。
- (1 in a == 1) rc2 expected ')'; ((1 in a)==1)=1; x=(1 in a)合法; (1 in a)+10=11; (1 in a ? "y":"n")合法。
- 区间: BEGIN{a[2]=1} (NR in a), NR==3 与 NR in a, NR==3 均打印第2,3行。
