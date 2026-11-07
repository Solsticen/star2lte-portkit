// Temporary static diagnostic launcher: no libc or linker dependencies.
// Runs the requested /system/bin/sh command, capturing stdout/stderr first.
.text
.global _start
_start:
    mov x19, sp
    ldr x20, [x19]
    add x21, x19, #8
    add x22, x20, #2
    add x22, x19, x22, lsl #3
    mov x0, #-100
    adr x1, logfile
    mov x2, #577 // O_WRONLY | O_CREAT | O_TRUNC
    mov x3, #416 // 0640
    mov x8, #56 // openat
    svc #0
    tbnz x0, #63, failed
    mov x23, x0
    mov x1, #1
    mov x2, #0
    mov x8, #24 // dup3
    svc #0
    mov x0, x23
    mov x1, #2
    mov x2, #0
    mov x8, #24
    svc #0
    mov x0, #1
    adr x1, banner
    mov x2, #banner_end-banner
    mov x8, #64 // write
    svc #0
    adr x0, shellpath
    str x0, [x21]
    mov x1, x21
    mov x2, x22
    mov x8, #221 // execve
    svc #0
failed:
    mov x0, #2
    adr x1, failtext
    mov x2, #failtext_end-failtext
    mov x8, #64
    svc #0
    mov x0, #125
    mov x8, #93 // exit
    svc #0
.section .rodata
logfile: .asciz "/data/local/tmp/portkit-bootlog-launch.txt"
shellpath: .asciz "/system/bin/sh"
banner: .ascii "portkit-static-launcher-started\n"
banner_end:
failtext: .ascii "portkit-static-launcher-open-or-exec-failed\n"
failtext_end:
.section .note.GNU-stack,"",@progbits
