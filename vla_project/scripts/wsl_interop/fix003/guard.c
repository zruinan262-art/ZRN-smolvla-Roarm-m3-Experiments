/* WSL-INTEROP-FIX-003。每个静态 ELF 只对应一个固定的 Windows 程序。
 * 不读用户配置，不搜 PATH，不调用命令解释器。每个程序在编译时固定身份。
 * 使用显式 execve 环境，WSLENV、LD_PRELOAD、脚本搜索路径都不向下传播。
 */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "target.h"

static int reject(const char *why, int code) {
    fprintf(stderr, "%s: %s\n", NAME, why);
    return code;
}

/* WIN-003 使用 System32 内的 nvidia-smi。其余六个程序逐字节核对
 * 受保护的 Windows 文件和 ELF 内嵌副本。部署目录不能位于项目可写根。 */
#if WIN_ID != 3
static int matches_payload(void) {
    struct stat st;
    unsigned char buf[4096];
    int fd = open(PROGRAM, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return 0;
    int ok = fstat(fd, &st) == 0 && S_ISREG(st.st_mode)
             && st.st_size == (off_t)sizeof(expected);
    size_t pos = 0;
    while (ok && pos < sizeof(expected)) {
        ssize_t n = read(fd, buf, sizeof buf);
        if (n <= 0 || (size_t)n > sizeof(expected)-pos ||
            memcmp(expected+pos, buf, (size_t)n)) ok = 0;
        else pos += (size_t)n;
    }
    close(fd);
    return ok;
}
#endif

int main(int argc, char **argv) {
    /* prefix_rule 是前缀匹配。即使是空字符串、--help 也在触及 Windows 前拒绝。 */
    if (argc != 1) return reject("REJECT_ARGUMENTS", 64);
    char self[512];
    ssize_t n = readlink("/proc/self/exe", self, sizeof(self)-1);
    if (n < 0 || (size_t)n >= sizeof(self)-1) return reject("REJECT_PATH", 65);
    self[n] = '\0';
    if (strcmp(argv[0], LAUNCHER) || strcmp(self, LAUNCHER))
        return reject("REJECT_PATH", 65);

    /* 仅继承本次 WSL 的互操作端点，绝不猜测或搜索其他会话的端点。 */
    const char *sock = getenv("WSL_INTEROP");
    const char head[] = "/run/WSL/";
    if (!sock || strncmp(sock, head, sizeof(head)-1))
        return reject("NO_WSL_INTEROP", 66);
    const char *p = sock + sizeof(head)-1;
    size_t digits = strspn(p, "0123456789");
    struct stat st;
    if (!digits || digits > 10 || strcmp(p+digits, "_interop") ||
        lstat(sock, &st) || !S_ISSOCK(st.st_mode))
        return reject("NO_WSL_INTEROP", 66);
    char endpoint[80];
    snprintf(endpoint, sizeof endpoint, "WSL_INTEROP=%s", sock);
    char *env[] = {endpoint, "WSL_DISTRO_NAME=Ubuntu-22.04", NULL};
    if (chdir("/mnt/c/Windows/System32") || close_range(3, ~0U, 0))
        return reject("UNSAFE_CONTEXT", 67);
    int input = open("/dev/null", O_RDONLY);
    if (input < 0 || dup2(input, 0) < 0) return reject("UNSAFE_INPUT", 67);
    if (input > 0) close(input);
#if WIN_ID == 3
    char *const args[] = {PROGRAM,
        "--query-gpu=index,name,driver_version,utilization.gpu,memory.total,memory.used,temperature.gpu",
        "--format=csv", NULL};
#else
    if (!matches_payload()) return reject("PAYLOAD_MISMATCH", 68);
    char *const args[] = {PROGRAM, NULL};
#endif
    execve(PROGRAM, args, env);
    return reject("WINDOWS_EXEC_FAILED", 69);
}
