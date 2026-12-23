#!/usr/bin/env python3
"""Run from the kernel source root: adapt the old KernelSU manual hooks to KernelSU-Next (legacy)."""
import re, pathlib

def edit(path, old, new, count=1):
    p = pathlib.Path(path)
    s = p.read_text()
    s2, n = re.subn(old, new, s, count=count, flags=re.S)
    if n != 1:
        raise SystemExit(f"{path}: pattern not found: {old}")
    p.write_text(s2)

# 1. Remove the old vfs_read hook (KernelSU-Next no longer has that function)
edit("fs/read_write.c", r"(#ifdef CONFIG_KSU\n)?extern int ksu_handle_vfs_read\(.*?;\n(#endif\n)?", "")
edit("fs/read_write.c", r"(#ifdef CONFIG_KSU\n)?[ \t]*ksu_handle_vfs_read\(.*?;\n([ \t]*#endif\n)?", "")

# 2. read() hook
edit("fs/read_write.c", r"(SYSCALL_DEFINE3\(read, unsigned int, fd,)",
     "#ifdef CONFIG_KSU\nextern void ksu_handle_sys_read(unsigned int fd);\n#endif\n\n\\1")
edit("fs/read_write.c", r"(SYSCALL_DEFINE3\(read, unsigned int, fd,[^{]*\{.*?ssize_t ret = -EBADF;\n)",
     "\\1#ifdef CONFIG_KSU\n\tksu_handle_sys_read(fd);\n#endif\n")

# 3. reboot() hook
edit("kernel/reboot.c", r"(SYSCALL_DEFINE4\(reboot,)",
     "#ifdef CONFIG_KSU\nextern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd, void __user **arg);\n#endif\n\n\\1")
edit("kernel/reboot.c", r"(int ret = 0;\n)(\n\t/\* We only trust)",
     "\\1\n#ifdef CONFIG_KSU\n\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);\n#endif\n\\2")

# 4. fstat() hooks
edit("fs/stat.c", r"(SYSCALL_DEFINE2\(newfstat,)",
     "#ifdef CONFIG_KSU\nextern void ksu_handle_newfstat_ret(unsigned int *fd, struct stat __user **statbuf_ptr);\n"
     "#if defined(__ARCH_WANT_STAT64) || defined(__ARCH_WANT_COMPAT_STAT64)\n"
     "extern void ksu_handle_fstat64_ret(unsigned long *fd, struct stat64 __user **statbuf_ptr);\n#endif\n#endif\n\n\\1")
edit("fs/stat.c", r"(SYSCALL_DEFINE2\(newfstat,.*?error = cp_new_stat\(&stat, statbuf\);\n)",
     "\\1#ifdef CONFIG_KSU\n\tksu_handle_newfstat_ret(&fd, &statbuf);\n#endif\n")
edit("fs/stat.c", r"(SYSCALL_DEFINE2\(fstat64,.*?error = cp_new_stat64\(&stat, statbuf\);\n)",
     "\\1#ifdef CONFIG_KSU\n\tksu_handle_fstat64_ret(&fd, &statbuf);\n#endif\n")
print("hooks applied")
