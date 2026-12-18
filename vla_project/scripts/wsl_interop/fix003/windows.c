/* WSL-INTEROP-FIX-003，分别构建无参数 Windows x64 程序。
 * 入口没有解释器、ShellExecute、任意路径或插件接口。WIN-003 直接用系统查询工具。
 */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#define COBJMACROS
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stddef.h>
#define COUNT(a) (sizeof(a) / sizeof((a)[0]))
#define RELEASE(x) do { if (x) { (x)->lpVtbl->Release(x); (x)=NULL; } } while (0)
#define CHECK(expr) do { if (FAILED(expr)) goto done; } while (0)

/* 只输出由程序自己构造的文本。绝不回显设备任意字符串。 */
static void say(const char *msg) {
    DWORD n = (DWORD)lstrlenA(msg), written = 0;
    if (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), msg, n, &written, NULL) || written != n)
        ExitProcess(74);
}
static BOOL no_arguments(void) {
    const WCHAR *p = GetCommandLineW();
    if (!*p) return FALSE;
    if (*p == L'"') {
        ++p;
        while (*p && *p != L'"') ++p;
        if (*p++ != L'"') return FALSE;
    } else {
        while (*p && *p != L' ' && *p != L'\t') ++p;
    }
    while (*p == L' ' || *p == L'\t') ++p;
    return !*p;
}

#if WIN_ID == 1
static UINT task(void) { say("WINDOWS_OK\r\n"); return 0; }

#elif WIN_ID == 2
/* 只读注册表映射，任何路径都不会调用串口 API 或创建设备句柄。 */
static UINT task(void) {
    HKEY key;
    LSTATUS status = RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"HARDWARE\\DEVICEMAP\\SERIALCOMM",
                                   0, KEY_QUERY_VALUE, &key);
    if (status == ERROR_FILE_NOT_FOUND) { say("NO_PORTS\r\n"); return 0; }
    if (status != ERROR_SUCCESS) return 10;
    DWORD found = 0;
    for (DWORD i = 0; ; ++i) {
        WCHAR name[512], port[32];
        DWORD len = COUNT(name), size = sizeof(port), type = 0;
        status = RegEnumValueW(key, i, name, &len, NULL, &type, (BYTE *)port, &size);
        if (status == ERROR_NO_MORE_ITEMS) break;
        if (status != ERROR_SUCCESS) { RegCloseKey(key); return 11; }
        if (type != REG_SZ || size % 2 || size < 10 || size > 18 ||
            port[0] != 'C' || port[1] != 'O' || port[2] != 'M' || port[size/2-1]) continue;
        char line[16] = "COM";
        DWORD j = 3;
        while (j < size/2-1 && port[j] >= '0' && port[j] <= '9') {
            line[j] = (char)port[j]; ++j;
        }
        if (j != size/2-1) continue;
        line[j++] = '\r'; line[j++] = '\n'; line[j] = 0;
        say(line); ++found;
    }
    RegCloseKey(key);
    if (!found) say("NO_PORTS\r\n");
    return 0;
}

#elif WIN_ID == 4
static void decimal(ULONGLONG n) {
    char buf[24]; int i = 23; buf[i] = 0;
    do { buf[--i] = (char)('0'+n%10); n /= 10; } while (n);
    say(buf+i);
}
/* 不遍历网络盘，仅读取本机项目相关的 C、F 盘可用字节和容量。 */
static UINT task(void) {
    const WCHAR *drives[2] = {L"C:\\", L"F:\\"};
    say("drive,available_bytes,total_bytes\r\n");
    UINT error = 0;
    for (int i=0; i<2; ++i) {
        ULARGE_INTEGER avail, total;
        say(i ? "F:," : "C:,");
        if (GetDriveTypeW(drives[i]) != DRIVE_FIXED ||
            !GetDiskFreeSpaceExW(drives[i], &avail, &total, NULL)) {
            say("UNAVAILABLE,UNAVAILABLE\r\n"); error = 12; continue;
        }
        decimal(avail.QuadPart); say(","); decimal(total.QuadPart); say("\r\n");
    }
    return error;
}

#elif WIN_ID >= 5 && WIN_ID <= 7
#include <ole2.h>
#include <bcrypt.h>
#include <wincodec.h>
#include <stdio.h>
/* 两个固定的 SHA-256 分别绑定历史设备标识和静态回看文件。
 * 不依赖可写目录的清单，不按任意路径加载 DLL。 */
static BOOL same_sha(BYTE *data, DWORD len, const char *expected) {
    BCRYPT_ALG_HANDLE alg = NULL;
    BCRYPT_HASH_HANDLE hash = NULL;
    BYTE val[32];
    BOOL ok = FALSE;
    if (BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, NULL, 0) != 0 ||
        BCryptCreateHash(alg, &hash, NULL, 0, NULL, 0, 0) != 0 ||
        BCryptHashData(hash, data, len, 0) != 0 ||
        BCryptFinishHash(hash, val, sizeof val, 0) != 0) goto done;
    const char *hex = "0123456789abcdef";
    for (int i=0; i<32; ++i)
        if (hex[val[i]>>4]!=expected[2*i] || hex[val[i]&15]!=expected[2*i+1]) goto done;
    ok = TRUE;
done:
    if (hash) BCryptDestroyHash(hash);
    if (alg) BCryptCloseAlgorithmProvider(alg,0);
    return ok;
}
#if WIN_ID != 5
/* 打开后核对 Windows 解析的最终路径，拒绝链接、设备和非预期目录。 */
static BOOL fixed_handle(HANDLE h, const WCHAR *path, BOOL is_dir) {
    WCHAR real[MAX_PATH];
    BY_HANDLE_FILE_INFORMATION info;
    DWORD n = GetFinalPathNameByHandleW(h, real, COUNT(real), FILE_NAME_NORMALIZED);
    return n>4 && n<COUNT(real) && GetFileType(h)==FILE_TYPE_DISK &&
        CompareStringOrdinal(real,4,L"\\\\?\\",4,FALSE)==CSTR_EQUAL &&
        CompareStringOrdinal(real+4,-1,path,-1,TRUE)==CSTR_EQUAL &&
        GetFileInformationByHandle(h,&info) &&
        !(info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DEVICE)) &&
        (!!(info.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) == is_dir);
}
#endif
#include "display.h"
#if WIN_ID == 7
#include "archive.h"
#else
#include "camera.h"
#endif
#else
#error invalid WIN_ID
#endif

void entry(void) {
    if (!no_arguments()) { say("REJECT_ARGUMENTS\r\n"); ExitProcess(64); }
    if (!SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32) ||
        !SetCurrentDirectoryW(L"C:\\Windows\\System32")) ExitProcess(67);
    ExitProcess(task());
}
