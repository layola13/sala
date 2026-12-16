import hashlib, subprocess, sys
HERE="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq"
BINS=[("asm",HERE+"/sajq-asm"),("llvm",HERE+"/sajq"),("bjq","/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")]
CASES=[
 ("empty_obj","{}","."),("empty_arr","[]","."),("empty_str",'""',"."),
 ("dup_small",'{"a":1,"b":2,"a":3}',"."),("dup_pos",'{"a":1,"b":2,"a":3}',"keys"),
 ("dup_many","{"+",".join('"k%d":%d'%(i%50,i) for i in range(500))+"}","."),
 ("dup_hash","{"+",".join('"k%06d":%d'%(i%30000,i) for i in range(100000))+"}","length"),
 ("dup_hash_keys","{"+",".join('"k%06d":%d'%(i%30000,i) for i in range(100000))+"}","keys|length"),
 ("nested128","["*128+"1"+"]"*128,"length"),
 ("nested129","["*129+"1"+"]"*129,"length"),
 ("esc_all",r'["\"\\\/\b\f\n\r\tAé"]',"."),
 ("esc_surrogate",r'["\ud83d\ude00"]',"."),
 ("esc_lone_high",r'["\ud83dx"]',"."),
 ("esc_lone_low",r'["\ude00"]',"."),
 ("esc_bad",r'["\x"]',"."),
 ("esc_short",r'["\u00"]',"."),
 ("ctrl_in_str",'["a\x01b"]',"."),
 ("utf8_raw",'["héllo→"]',"."),
 ("utf8_bad",'["\xff"]',"."),
 ("str_32",'"'+"a"*32+'"',"length"),
 ("str_33",'"'+"a"*33+'"',"length"),
 ("str_1000",'"'+"a"*1000+'"',"length"),
 ("str_run_boundary",'"'+"a"*31+chr(92)+"n"+"b"*40+'"',"length"),
 ("key_33",'{"'+"k"*33+'":1}',"keys"),
 ("ws_mix",' \t\r\n { "a" : [ 1 , 2 ] } \n',"."),
 ("ws_only","   \n","."),
 ("num_forms","[0,-0,1,-1,3.14,1e10,1E-5,0.5,-0.5e+2]","."),
 ("num_leading_zero","[01]","."),
 ("num_trail_dot","[1.]","."),
 ("num_plus","[+1]","."),
 ("num_minus_only","[-]","."),
 ("lit_true1","[true1]","."),
 ("lit_nullx","[nullx]","."),
 ("arr_trail_comma","[1,2,]","."),
 ("obj_trail_comma",'{"a":1,} ', "."),
 ("obj_no_colon",'{"a" 1}',"."),
 ("obj_no_quote",'{a:1}',"."),
 ("arr_unclosed","[1,2","."),
 ("obj_unclosed",'{"a":1',"."),
 ("str_unclosed",'["abc',"."),
 ("two_values","1 2","."),
 ("two_values_str",'1"a"',"."),
 ("deep_obj",'{"a":{"b":{"c":[1,{"d":2}]}}}',"."),
 ("arr_mixed",'[1,"two",true,false,null,{"x":[]},[[]]]',"."),
 ("big_arr_len","["+",".join(str(i) for i in range(200000))+"]","length"),
 ("big_obj_keys","{"+",".join('"k%06d":%d'%(i,i) for i in range(100000))+"}","keys|length"),
 ("empty_key",'{"":1}',"keys"),
 ("key_esc",r'{"a\nb":1}',"keys"),
 ("unicode_key",'{"é":1,"e":2}',"keys"),
]
fails=0
for name,data,q in CASES:
    res={}
    for bn,bp in BINS:
        p=subprocess.run([bp,q],input=data.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        res[bn]=(p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12], len(p.stderr)>0)
    gt=res["bjq"]
    ok = res["asm"]==gt and res["llvm"]==gt
    if not ok:
        fails+=1
        print("FAIL",name,"asm",res["asm"],"llvm",res["llvm"],"bjq",gt)
print("probes-58116: %d/%d pass" % (len(CASES)-fails, len(CASES)))
sys.exit(1 if fails else 0)
