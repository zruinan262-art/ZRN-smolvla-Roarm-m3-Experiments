/* WIN-006 专用。文件名只由 UTC、进程号和采样槽生成。每次创建新目录，
 * 锁住各级路径，不进入 reparse point，不覆盖旧文件。缺帧直接标记未完成。 */
static const WCHAR *roots[]={
    L"F:\\VLA_Resources", L"F:\\VLA_Resources\\Camera",
    L"F:\\VLA_Resources\\Camera\\CAM-001",
    L"F:\\VLA_Resources\\Camera\\CAM-001\\Outputs"
};
static HANDLE folders[5];
static WCHAR session[180];
static char index_csv[4096];
static DWORD cursor, saved, next_slot;
static ULONGLONG first_tick;

static BOOL pin_dir(const WCHAR *path, int i) {
    HANDLE h=CreateFileW(path,FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE,
        NULL,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if (h==INVALID_HANDLE_VALUE) return FALSE;
    folders[i]=h;
    return fixed_handle(h,path,TRUE);
}
static BOOL prepare_folder(void) {
    if (GetDriveTypeW(L"F:\\")!=DRIVE_FIXED) return FALSE;
    for (int i=0;i<4;i++) if (!pin_dir(roots[i],i)) return FALSE;
    ULARGE_INTEGER avail;
    if (!GetDiskFreeSpaceExW(roots[3],&avail,NULL,NULL) || avail.QuadPart<1073741824ULL)
        return FALSE;
    SYSTEMTIME t;
    GetSystemTime(&t);
    if (_snwprintf_s(session,COUNT(session),_TRUNCATE,L"%s\\WIN-006-%04u%02u%02uT%02u%02u%02u%03uZ-%u",
        roots[3],t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,t.wMilliseconds,
        GetCurrentProcessId()) < 0) return FALSE;
    if (!CreateDirectoryW(session,NULL) || !pin_dir(session,4)) return FALSE;
    if (FAILED(StringCchCopyA(index_csv,COUNT(index_csv),"slot,source_sequence,relative_arrival_ms,jpeg_bytes\r\n"))) return FALSE;
    cursor=(DWORD)lstrlenA(index_csv);
    char msg[200];
    if (!WideCharToMultiByte(CP_UTF8,0,session,-1,msg,sizeof msg,NULL,NULL)) return FALSE;
    say(msg); say("\r\n");
    return TRUE;
}
static BOOL create_output(const WCHAR *leaf,const void *data,DWORD n) {
    WCHAR path[MAX_PATH];
    if (_snwprintf_s(path,COUNT(path),_TRUNCATE,L"%s\\%s",session,leaf) < 0) return FALSE;
    HANDLE f=CreateFileW(path,GENERIC_WRITE|FILE_READ_ATTRIBUTES,0,NULL,CREATE_NEW,
                          FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if (f==INVALID_HANDLE_VALUE) return FALSE;
    DWORD written=0;
    BOOL ok=fixed_handle(f,path,FALSE) && WriteFile(f,data,n,&written,NULL) && written==n;
    return CloseHandle(f) && ok;
}
static BOOL save_slot(ULONGLONG tick,DWORD seq,DWORD n) {
    if (!first_tick) first_tick=tick;
    ULONGLONG elapsed=tick-first_tick;
    if (elapsed>=5000) return TRUE;
    DWORD slot=(DWORD)(elapsed/100);
    if (slot<next_slot) return TRUE;
    WCHAR file[24];
    if (_snwprintf_s(file,COUNT(file),_TRUNCATE,L"%04u.jpg",slot) < 0) return FALSE;
    if (cursor>sizeof(index_csv)-80 || !create_output(file,image,n)) return FALSE;
    if (_snprintf_s(index_csv+cursor,COUNT(index_csv)-cursor,_TRUNCATE,"%u,%u,%u,%u\r\n",slot,seq,(DWORD)elapsed,n) < 0) return FALSE;
    cursor=(DWORD)lstrlenA(index_csv);
    ++saved; next_slot=slot+1;
    return TRUE;
}
static BOOL finish_folder(BOOL clean) {
    BOOL ok=FALSE;
    if (cursor && create_output(L"frames.csv",index_csv,cursor)) {
        const char *marker="CAM-001 1920x1080 MJPG 10Hz 5s CAMERA_ONLY training_eligible=false\r\n";
        ok=clean && saved==50;
        if (!create_output(ok?L"COMPLETE.txt":L"INCOMPLETE.txt",marker,(DWORD)lstrlenA(marker)))
            ok=FALSE;
    }
    for (int i=4;i>=0;i--) if (folders[i]) CloseHandle(folders[i]);
    return ok;
}
