/* AUTO-APPROVAL-001 / WSL-INTEROP-FIX-002
 * Windows x64 的 M1 启动器自检版。唯一入口为 --self-test。
 * 以数据形式读取三个固定的普通文件。没有采集模式、命令解释器或子进程。
 * 快照变更时须重新核对输入，再生成新版本，不能从外部文件加载白名单。
 */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <bcrypt.h>

typedef struct {
    const WCHAR *path;
    DWORD size;
    const char *sha256;
} Expected;

static const Expected files[] = {
    { L"F:\\Robot_Experiments\\M1-Static.cmd", 346,
      "7f844014498b4fbcb7ef45e6659858ee688b1dc1082eb8cf24e9162c5c8bc5b3" },
    { L"F:\\VLA_Resources\\SmolVLA\\M3S-SMOL-TRAIN-002\\static\\"
      L"static-20261217T123105Z\\windows\\windows_static.py", 7522,
      "3d3784b1638a2258afec197860b6d2f167257e5013e2026be48a1760be09f8aa" },
    { L"F:\\VLA_Resources\\Camera\\CAM-001\\Software\\win-camera-env\\Scripts\\python.exe",
      255200, "16a377d348c3a0c8d3a58d222d96807065dd0dcd9438c6025900c842ec836603" }
};

/* 一次只处理一个有长度上限的文件，绝不把内容当作可运行代码或输出。 */
static BYTE data[255200];
typedef NTSTATUS (WINAPI *HashOnce)(BCRYPT_ALG_HANDLE, PUCHAR, ULONG,
                                    PUCHAR, ULONG, PUCHAR, ULONG);
static HashOnce hash_once;
static BCRYPT_ALG_HANDLE algorithm;

static void finish(const char *text, UINT status) {
    DWORD n = 0, done = 0;
    while (text[n]) ++n;
    if (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), text, n, &done, NULL) || done != n)
        status = 8;
    ExitProcess(status);
}

/* Codex 规则按前缀匹配。这里再检查完整命令行，追加参数、空参数均被拒绝。 */
static BOOL only_self_test(void) {
    const WCHAR *p = GetCommandLineW();
    if (*p == L'"') {
        ++p;
        while (*p && *p != L'"') ++p;
        if (!*p) return FALSE;
        ++p;
    } else {
        while (*p && *p != L' ' && *p != L'\t') ++p;
    }
    if (*p != L' ' && *p != L'\t') return FALSE;
    while (*p == L' ' || *p == L'\t') ++p;
    return CompareStringOrdinal(p, -1, L"--self-test", -1, FALSE) == CSTR_EQUAL ||
           CompareStringOrdinal(p, -1, L"\"--self-test\"", -1, FALSE) == CSTR_EQUAL;
}

static BOOL verify(const Expected *item) {
    /* 拒绝通过目录联接、符号链接或设备名改道，先核对路径再读取。 */
    WCHAR path[MAX_PATH];
    if (lstrlenW(item->path) >= MAX_PATH - 5 || item->size > sizeof(data)) return FALSE;
    lstrcpyW(path, item->path);
    for (int i = 3; path[i]; ++i) {
        if (path[i] != L'\\') continue;
        path[i] = 0;
        DWORD attr = GetFileAttributesW(path);
        if (attr == INVALID_FILE_ATTRIBUTES || !(attr & FILE_ATTRIBUTE_DIRECTORY) ||
            (attr & FILE_ATTRIBUTE_REPARSE_POINT)) return FALSE;
        path[i] = L'\\';
    }
    HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                              FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (file == INVALID_HANDLE_VALUE) return FALSE;
    BY_HANDLE_FILE_INFORMATION info;
    DWORD len = GetFinalPathNameByHandleW(file, path, MAX_PATH, FILE_NAME_NORMALIZED);
    DWORD read = 0;
    BOOL ok = GetFileType(file) == FILE_TYPE_DISK &&
              len > 4 && len < MAX_PATH &&
              CompareStringOrdinal(path, 4, L"\\\\?\\", 4, FALSE) == CSTR_EQUAL &&
              CompareStringOrdinal(path + 4, -1, item->path, -1, TRUE) == CSTR_EQUAL &&
              GetFileInformationByHandle(file, &info) &&
              !(info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT |
                                         FILE_ATTRIBUTE_DEVICE)) &&
              !info.nFileSizeHigh && info.nFileSizeLow == item->size &&
              ReadFile(file, data, item->size, &read, NULL) && read == item->size;
    CloseHandle(file);
    if (!ok) return FALSE;
    BYTE digest[32];
    if (hash_once(algorithm, NULL, 0, data, read, digest, sizeof(digest)) != 0) return FALSE;
    const char *hex = "0123456789abcdef";
    for (unsigned i = 0; i < sizeof(digest); ++i) {
        if (hex[digest[i] >> 4] != item->sha256[2*i] ||
            hex[digest[i] & 15] != item->sha256[2*i+1]) return FALSE;
    }
    return TRUE;
}

void entry(void) {
    if (!only_self_test()) finish("M1_REJECT_ARGUMENTS\r\n", 2);
    /* 只向系统目录索取哈希库。导入表仅依赖 Windows 核心库。 */
    if (!SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32))
        finish("M1_SYSTEM_PATH_ERROR\r\n", 3);
    HMODULE lib = LoadLibraryExW(L"bcrypt.dll", NULL, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!lib) finish("M1_HASH_UNAVAILABLE\r\n", 3);
    __typeof__(&BCryptOpenAlgorithmProvider) open_algorithm =
        (__typeof__(&BCryptOpenAlgorithmProvider))GetProcAddress(lib, "BCryptOpenAlgorithmProvider");
    hash_once = (HashOnce)GetProcAddress(lib, "BCryptHash");
    if (!open_algorithm || !hash_once ||
        open_algorithm(&algorithm, BCRYPT_SHA256_ALGORITHM, NULL, 0) != 0)
        finish("M1_HASH_UNAVAILABLE\r\n", 3);
    if (!verify(&files[0])) finish("M1_CMD_MISMATCH\r\n", 4);
    if (!verify(&files[1])) finish("M1_SOURCE_MISMATCH\r\n", 5);
    if (!verify(&files[2])) finish("M1_RUNTIME_MISMATCH\r\n", 6);
    finish("M1_WINDOWS_SELF_TEST_OK files=3 sha256=3 hardware=0 capture=0\r\n", 0);
}
