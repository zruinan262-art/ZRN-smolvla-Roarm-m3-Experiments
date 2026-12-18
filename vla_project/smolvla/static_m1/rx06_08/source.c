/* RX08 相机数据接口。仅供单进程获取原始 MJPG 字节，无文件、串口或用户输入。 */
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0A00
#define COBJMACROS
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stddef.h>
#include <ole2.h>
#include <bcrypt.h>
#include <stdio.h>
#define RELEASE(x) do { if (x) { (x)->lpVtbl->Release(x); (x)=NULL; } } while (0)
#define CHECK(expr) do { if (FAILED(expr)) goto done; } while (0)
#define EXPORT __declspec(dllexport)
static BOOL initialized;
EXPORT ULONGLONG qpc(void) {
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    return t.QuadPart;
}
EXPORT ULONGLONG frequency(void) {
    LARGE_INTEGER t;
    QueryPerformanceFrequency(&t);
    return t.QuadPart;
}
/* 复用项目的 CAM-001 身份校验及硬件直连函数。编译时不包含原 Windows 启动入口。 */
#include "directshow_source.h"
EXPORT BOOL start_mjpg(void) {
    HRESULT hr=CoInitializeEx(NULL, COINIT_MULTITHREADED);
    if (FAILED(hr)) return FALSE;
    initialized=TRUE;
    return start_video();
}
EXPORT DWORD next_mjpg(DWORD prev, BYTE *out, DWORD cap, DWORD *id, ULONGLONG *tick) {
    DWORD n=0;
    AcquireSRWLockShared(&lock);
    if (sequence!=prev && bytes && bytes<=cap) {
        n=bytes; *id=sequence; *tick=arrived;
        memcpy(out,latest,n);
    }
    ReleaseSRWLockShared(&lock);
    return n;
}
EXPORT void release_mjpg(void) {
    if (control) IMediaControl_Stop(control);
    if (grabber) ISampleGrabber_SetCallback(grabber,NULL,1);
    RELEASE(control); RELEASE(grabber); RELEASE(graph);
    if (initialized) { CoUninitialize(); initialized=FALSE; }
}
BOOL WINAPI entry(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)instance; (void)reason; (void)reserved; return TRUE;
}
