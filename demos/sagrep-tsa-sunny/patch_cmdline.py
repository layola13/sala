import pathlib
p = pathlib.Path('sagrep.sa')
s = p.read_text()
old = '''@__ts_host_cmdline() -> ptr:
L_ENTRY:
    hslot = stack_alloc 8
    st = call @sa_std_fs_read_file(&TSC_CMDLINE, 18, 1048576, &hslot)
    !st
    fb = load hslot+0 as u64
    fd = call @sa_fs_read_buffer_data(fb)
    fl = call @sa_fs_read_buffer_len(fb)
    s = call @__ts_host_str_from(fd, fl)
    !fd
    !fl
    !fb
    return s
'''
new = '''@__ts_host_cmdline() -> ptr:
L_ENTRY:
    cpath = alloc 19
    src = &TSC_CMDLINE
    cp = call @memcpy(&cpath, &src, 18)
    !cp
    !src
    endp = ptr_add cpath, 18
    z8 = trunc 0 as u8
    store endp+0, z8 as u8
    !z8
    !endp
    fd = call @open(&cpath, 0)
    !cpath
    buf = alloc 65536
    n = call @read(fd, &buf, 65536)
    cl = call @close(fd)
    !cl
    !fd
    s = call @__ts_host_str_from(buf, n)
    !buf
    !n
    return s
'''
assert old in s
p.write_text(s.replace(old, new))
print('patched')
