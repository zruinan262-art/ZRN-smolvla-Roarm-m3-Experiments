/* WIN-007。只读取 M1 既有导出中的 JPEG 数据。摘要覆盖整份文件，
 * 解析范围仅为 input JSON。不会执行 HTML、JS 或相邻的 .cmd。 */
#include <wincrypt.h>
#include <strsafe.h>
static BYTE page[24055763], photo[131072];
static DWORD begin[296], size[296];

static BOOL index_archive(void) {
    const WCHAR *name=L"F:\\Robot_Experiments\\M1.html";
    HANDLE f=CreateFileW(name,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,
                         FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if (f==INVALID_HANDLE_VALUE) return FALSE;
    LARGE_INTEGER len; DWORD n=0;
    BOOL ok=fixed_handle(f,name,FALSE) && GetFileSizeEx(f,&len) && len.QuadPart==sizeof page &&
            ReadFile(f,page,sizeof page,&n,NULL) && n==sizeof page;
    CloseHandle(f);
    if (!ok || !same_sha(page,n,"3380526bc11b565c16c39d03eebc90c18fffe5ee508c3e073286b467d313a6c3"))
        return FALSE;
    const char tag[]="data:image/jpeg;base64,";
    const DWORD end=24050411;
    DWORD found=0;
    for (DWORD pos=232634; pos+sizeof(tag)<end; ++pos) {
        if (page[pos]!='d') continue;
        DWORD j=0;
        while (j<sizeof(tag)-1 && page[pos+j]==tag[j]) ++j;
        if (j!=sizeof(tag)-1) continue;
        if (found>=COUNT(begin)) return FALSE;
        begin[found]=pos+=j;
        while (pos<end && page[pos]!='"') ++pos;
        size[found]=pos-begin[found];
        if (pos==end || size[found]>sizeof photo) return FALSE;
        ++found;
    }
    return found==COUNT(begin);
}

static UINT task(void) {
    if (!index_archive()) { say("M1_ARCHIVE_MISMATCH\r\n"); return 20; }
    if (FAILED(CoInitializeEx(NULL,COINIT_APARTMENTTHREADED))) return 21;
    UINT code=22;
    if (!open_window(L"M1 静态记录")) goto done;
    ULONGLONG next=0;
    int last=-1;
    while (!stop) {
        pump();
        ULONGLONG now=GetTickCount64();
        if (playing && now>=next && last==selected) {
            if (selected==295) playing=FALSE;
            else ++selected;
        }
        if (selected!=last) {
            DWORD len=sizeof photo;
            if (!CryptStringToBinaryA((char *)page+begin[selected],size[selected],CRYPT_STRING_BASE64,
                                     photo,&len,NULL,NULL) || !decode(photo,len,960,540)) goto done;
            int hz=(selected<96 || (selected>=146 && selected<246))?20:10;
            WCHAR title[180];
            if (_snwprintf_s(title,COUNT(title),_TRUNCATE,L"M1 实拍回看  ·  第 %d 轮  ·  %d Hz  ·  %d / 296     左右键翻帧  空格播放/暂停  Esc 关闭",
                      selected<146?2:1,hz,selected+1) < 0) goto done;
            SetWindowTextW(window,title);
            last=selected; next=now+1000/hz;
        }
        MsgWaitForMultipleObjects(0,NULL,FALSE,playing?10:150,QS_ALLINPUT);
    }
    code=0;
done:
    close_window(); CoUninitialize();
    return code;
}
