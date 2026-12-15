import subprocess
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
B5="/media/vdb/xiaohuoji-work/sajq-buf7-proto-53354/sajq-asm-buf7"
B7="/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-asm-buf9"
B7L="/media/vdb/xiaohuoji-work/sajq-buf9-proto-53354/sajq-llvm-buf9"
# (filter, input bytes) ; compare rc+stdout+stderr buf7 vs buf5 (regression) and buf7 vs bjq (GT, report only)
CASES=[]
def add(f,inp): CASES.append((f,inp))
# plain runs and boundaries
add(".", b'"hello world"')
add(".", b'""')
add(".", b'"a"')
add(".", b'"' + b"x"*10000 + b'"')
add(".", b'["' + b"y"*5000 + b'","' + b"z"*5000 + b'"]')
add(".", b'"tab\\there"')
add(".", b'"esc at end\\\\"')
add(".", b'"\\"start esc"')
add(".", b'"a\\"b\\\\c\\/d\\be\\ff\\ng\\rh\\ti"')
add(".", b'"\\u0041\\u00e9\\u4e2d\\u6587"')
add(".", b'"\\ud83d\\ude00"')          # surrogate pair
add(".", b'"\\ud83dx"')                # lone high surrogate
add(".", b'"\\ude00"')                 # lone low surrogate
add(".", b'"\\ud83d\\u0041"')          # high + non-low
add(".", b'"\\u00"')                   # short hex
add(".", b'"\\uzzzz"')                 # bad hex
add(".", b'"\\q"')                     # bad escape
add(".", b'"unterminated')
add(".", b'"unterminated\\')
add(".", b'"raw\ttab"')                # raw control byte in JSON string
add(".", b'"raw\x01ctl"')
add(".", b'"raw\x7fdel"')
add(".", '"caf\xc3\xa9 \xe4\xb8\xad\xe6\x96\x87 \xf0\x9f\x98\x80"'.encode("latin1"))
add(".", b'"\xff\xfe invalid utf8"')
add(".", b'"\xc3\x28 bad seq"')
add(".", b'"\xe4\xb8 truncated"')
add(".", b'"\xc0\x80 overlong"')
add(".", b'{"ke\\u0079":1,"plain":2}')
add(".", b'{"a":1,"a":2}')
add(".a", b'{"a":"v\\u0061l"}')
add("tojson", b'["x\\ny","\\u0001","\\ud83d\\ude00"]')
add("length", b'"\\ud83d\\ude00\\ud83d\\ude00"')
add(".", b'["' + b"a"*100 + b'\\n' + b"b"*100 + b'\\u0041' + b"c"*100 + b'"]')
add(".", b'"' + b"\\n"*200 + b'"')
add(".", b'"' + b"ab\\u00e9"*200 + b'"')
# filter-string path (fstrs): interpolation and escapes in filter
add('"a\\(.x)b"', b'{"x":1}')
add('"\\(.x)\\(.y)"', b'{"x":"s","y":2}')
add('"pre\\(.)post"', b'"mid"')
add('"\\u0041\\(.)"', b'1')
add('"esc \\"q\\" \\(.)"', b'2')
add('"\\(.[0])\\(.[1])"', b'["a","b"]')
add('"tab\\t\\(.)"', b'3')
# cap neighborhood: long string near strs cap is 128MiB - too big for probe; use many-string accumulation
add("length", b'["' + b"q"*1000000 + b'"]')
add(".", b'["' + b"q"*100000 + b'","' + b"r"*100000 + b'"]')
add("tojson|length", b'["' + b"s"*50000 + b'"]')
# buf8 threshold boundary: plain runs of length 1..16 between escapes
for _n in (1,2,3,5,7,8,9,10,16):
    add(".", b'"' + b"a"*_n + b"\\n" + b"b"*_n + b"\\t" + b"c"*_n + b'"')
add(".", b'"' + (b"x\\n"*50) + b'"')
add(".", b'"' + (b"xy\\n"*50) + b'"')
add(".", b'"' + (b"abcdefg\\n"*20) + b'"')
add(".", b'"' + (b"abcdefgh\\n"*20) + b'"')
add(".", b'"' + (b"abcdefghi\\n"*20) + b'"')
add(".", b'"' + b"a"*7 + b"\\u00e9" + b"b"*8 + b"\\u00e9" + b"c"*9 + b'"')
add("tojson", b'"' + (b"q\\" + b'"') + b"r\\\\"*30 + b'"')
# buf9 peek boundary: single plain byte before each terminator class
add(".", b'"a\\nb"')
add(".", b'"a\\"b"')
add(".", b'"a\\\\b"')
add(".", b'"a\\u00e9b"')
add(".", b'"ab\\nc"')
add(".", b'"a"')
add(".", b'"ab"')
add(".", b'"a\\u0041"')
def run(b,f,inp):
    p=subprocess.run([b,f],input=inp,capture_output=True)
    return p.returncode,p.stdout,p.stderr
reg=0; gt=0; par=0
for i,(f,inp) in enumerate(CASES):
    r5=run(B5,f,inp); r7=run(B7,f,inp); r7l=run(B7L,f,inp); rb=run(BJQ,f,inp)
    if r7!=r5:
        reg+=1; print("REG cell %d f=%s b7=%s/%d/%d b5=%s/%d/%d"%(i,f,r7[0],len(r7[1]),len(r7[2]),r5[0],len(r5[1]),len(r5[2])),flush=True)
    if r7l!=r7:
        par+=1; print("PAR cell %d f=%s b7l=%s b7=%s"%(i,f,r7l[0],r7[0]),flush=True)
    if r7!=rb:
        gt+=1; print("GTDIFF cell %d f=%s b7=%s/%d bjq=%s/%d (b5==bjq: %s)"%(i,f,r7[0],len(r7[1]),rb[0],len(rb[1]),r5==rb),flush=True)
print("cells=%d reg_fails=%d par_fails=%d gt_diffs=%d"%(len(CASES),reg,par,gt))
