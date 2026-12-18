/* 共用一个只显示内存 JPEG 的窗口。没有文件选择器、网页引擎或外部链接。 */
static IWICImagingFactory *wic;
static BITMAPINFO info;
static BYTE pixels[1920*1080*4];
static HWND window;
static BOOL stop;
#if WIN_ID == 7
static int selected;
static BOOL playing;
#endif

static BOOL decode(BYTE *jpeg, DWORD length, UINT width, UINT height) {
    IWICStream *stream=NULL;
    IWICBitmapDecoder *decoder=NULL;
    IWICBitmapFrameDecode *frame=NULL;
    IWICFormatConverter *convert=NULL;
    BOOL ok=FALSE;
    UINT w=0,h=0;
    if (length<4 || jpeg[0]!=0xff || jpeg[1]!=0xd8) return FALSE;
    CHECK(IWICImagingFactory_CreateStream(wic,&stream));
    CHECK(IWICStream_InitializeFromMemory(stream,jpeg,length));
    /* 显式限定系统 JPEG 解码器与原始尺寸。 */
    CHECK(CoCreateInstance(&CLSID_WICJpegDecoder,NULL,CLSCTX_INPROC_SERVER,
                           &IID_IWICBitmapDecoder,(void **)&decoder));
    CHECK(IWICBitmapDecoder_Initialize(decoder,(IStream *)stream,WICDecodeMetadataCacheOnDemand));
    CHECK(IWICBitmapDecoder_GetFrame(decoder,0,&frame));
    CHECK(IWICBitmapFrameDecode_GetSize(frame,&w,&h));
    if (w!=width || h!=height || w>1920 || h>1080) goto done;
    CHECK(IWICImagingFactory_CreateFormatConverter(wic,&convert));
    CHECK(IWICFormatConverter_Initialize(convert,(IWICBitmapSource *)frame,
        &GUID_WICPixelFormat32bppBGR,WICBitmapDitherTypeNone,NULL,0,WICBitmapPaletteTypeCustom));
    CHECK(IWICFormatConverter_CopyPixels(convert,NULL,4*w,sizeof pixels,pixels));
    info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth=(LONG)w; info.bmiHeader.biHeight=-(LONG)h;
    info.bmiHeader.biPlanes=1; info.bmiHeader.biBitCount=32;
    InvalidateRect(window,NULL,FALSE);
    ok=TRUE;
done:
    RELEASE(convert); RELEASE(frame); RELEASE(decoder); RELEASE(stream);
    return ok;
}

static LRESULT CALLBACK messages(HWND hwnd,UINT msg,WPARAM key,LPARAM lparam) {
    if (msg==WM_CLOSE || msg==WM_DESTROY) { stop=TRUE; return 0; }
    if (msg==WM_KEYDOWN) {
        if (key==VK_ESCAPE || key=='Q') stop=TRUE;
#if WIN_ID == 7
        if (key==VK_LEFT || key==VK_RIGHT || key==VK_HOME || key==VK_END) playing=FALSE;
        if (key==VK_LEFT && selected>0) --selected;
        if (key==VK_RIGHT && selected<295) ++selected;
        if (key==VK_HOME) selected=0;
        if (key==VK_END) selected=295;
        if (key==VK_SPACE && !(lparam & (1L<<30))) playing=!playing;
#endif
        return 0;
    }
    if (msg==WM_PAINT) {
        PAINTSTRUCT ps;
        HDC dc=BeginPaint(hwnd,&ps);
        RECT rect;
        GetClientRect(hwnd,&rect);
        FillRect(dc,&rect,(HBRUSH)GetStockObject(BLACK_BRUSH));
        if (info.bmiHeader.biWidth) {
            int w=rect.right, h=rect.bottom;
            if (w*9 > h*16) w=h*16/9; else h=w*9/16;
            SetStretchBltMode(dc,COLORONCOLOR);
            StretchDIBits(dc,(rect.right-w)/2,(rect.bottom-h)/2,w,h,0,0,
                info.bmiHeader.biWidth,-info.bmiHeader.biHeight,pixels,&info,DIB_RGB_COLORS,SRCCOPY);
        }
        EndPaint(hwnd,&ps);
        return 0;
    }
    return DefWindowProcW(hwnd,msg,key,lparam);
}
static BOOL open_window(const WCHAR *title) {
    WNDCLASSW wc={0};
    wc.lpfnWndProc=messages; wc.hInstance=GetModuleHandleW(NULL);
    wc.lpszClassName=L"RoArmFixedDisplay003";
    wc.hCursor=LoadCursorW(NULL,IDC_ARROW);
    if (FAILED(CoCreateInstance(&CLSID_WICImagingFactory,NULL,CLSCTX_INPROC_SERVER,
               &IID_IWICImagingFactory,(void **)&wic)) || !RegisterClassW(&wc)) return FALSE;
    window=CreateWindowExW(0,wc.lpszClassName,title,WS_OVERLAPPEDWINDOW|WS_VISIBLE,
                            CW_USEDEFAULT,CW_USEDEFAULT,1000,608,NULL,NULL,wc.hInstance,NULL);
    return window!=NULL;
}
static void pump(void) {
    MSG msg;
    while (PeekMessageW(&msg,NULL,0,0,PM_REMOVE)) {
        if (msg.message==WM_QUIT) stop=TRUE;
        TranslateMessage(&msg); DispatchMessageW(&msg);
    }
}
static void close_window(void) {
    if (window) DestroyWindow(window);
    RELEASE(wic);
}
