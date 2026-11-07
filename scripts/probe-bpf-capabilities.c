/* Read-only capability diagnostics: no pinning or attachment; all FDs closed. */
typedef unsigned long u64;
typedef unsigned int u32;
typedef unsigned char u8;
static long call3(long n, long a, long b, long c) {
    register long x0 __asm__("x0") = a;
    register long x1 __asm__("x1") = b;
    register long x2 __asm__("x2") = c;
    register long x8 __asm__("x8") = n;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory", "cc");
    return x0;
}
void *memset(void *p, int c, u64 n) { u8 *b=p; while(n--) *b++=c; return p; }
static void print(const char *s) { u64 n=0; while(s[n]) n++; call3(64,1,(long)s,n); }
static void result(const char *s, long r) {
    char buf[32]; int n=0; unsigned long v = r < 0 ? -r : r;
    print(s); print(": "); if(r<0) print("-");
    do { buf[n++]=(char)('0'+v%10); v/=10; } while(v);
    while(n) call3(64,1,(long)&buf[--n],1);
    print("\n");
}
struct map_attr {u32 type,key_size,value_size,max_entries,flags,inner_fd,numa;char name[16];u32 ifindex,btf_fd,btf_key,btf_value,btf_vmlinux;u64 extra;};
struct insn {u8 code,regs;short offset;int immediate;};
struct prog_attr {u32 type,count;u64 insns,license;u32 log_level,log_size;u64 log_buf;u32 kern_version,flags;char name[16];u32 ifindex,expected_attach_type;};
struct info_attr {u32 fd,size;u64 data;};
static void map_test(u32 type,const char *name,u32 value,u32 count) {
    struct map_attr a; memset(&a,0,sizeof(a)); a.type=type;a.key_size=type==27?0:4;a.value_size=value;a.max_entries=count;
    long fd=call3(280,0,(long)&a,sizeof(a));result(name,fd<0?fd:0);
    if(fd>=0) {
        if(type==2) {u8 data[128]; memset(data,0,sizeof(data)); struct info_attr info={(u32)fd,sizeof(data),(u64)data};result("OBJ_GET_INFO_BY_FD",call3(280,15,(long)&info,sizeof(info)));}
        call3(57,fd,0,0);
    }
}
static void prog_test(u32 type,const char *name) {
    struct insn code[]={{0xb7,0,0,1},{0x95,0,0,0}};
    struct prog_attr a;memset(&a,0,sizeof(a));a.type=type;a.count=2;a.insns=(u64)code;a.license=(u64)"GPL";
    /* CGROUP_SOCK_ADDR requires a real expected attach type (INET4_CONNECT=10). */
    if(type==18)a.expected_attach_type=10;
    long fd=call3(280,5,(long)&a,sizeof(a));result(name,fd<0?fd:0);
    if(fd>=0) {
        if(type==1) {
            u8 data[256];memset(data,0,sizeof(data));
            struct info_attr info={(u32)fd,sizeof(data),(u64)data};
            long rc=call3(280,15,(long)&info,sizeof(info));result("PROG_GET_INFO",rc);
            if(rc==0)result("JITED_PROG_LEN",*(u32*)(data+16));
        }
        call3(57,fd,0,0);
    }
}
void _start(void) {
    print("BPF capability probe v2: status 0=success; negative=Linux errno; no programs attached\n");
    map_test(1,"HASH",8,2);map_test(2,"ARRAY",8,2);map_test(5,"PERCPU_HASH",8,2);map_test(6,"PERCPU_ARRAY",8,2);
    map_test(14,"DEVMAP",4,2);map_test(15,"SOCKMAP",4,2);map_test(27,"RINGBUF",0,4096);
    prog_test(1,"SOCKET_FILTER");prog_test(3,"SCHED_CLS");prog_test(6,"XDP");prog_test(8,"CGROUP_SKB");prog_test(18,"CGROUP_SOCK_ADDR");
    call3(94,0,0,0);for(;;){}
}
