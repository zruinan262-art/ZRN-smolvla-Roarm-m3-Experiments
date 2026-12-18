/* WIN-005 / WIN-006。沿用 camera_enum.ps1 的 DirectShow DevicePath、
 * windows_static.py 的设备摘要算法与 MJPG 模式。只绑定已核对的 moniker，
 * 不按索引重开，不允许切到默认摄像头。此文件仅用于静态构建与审查。
 */
#include <dshow.h>
#include <qedit.h>
#include <string.h>
extern const CLSID CLSID_SampleGrabber, CLSID_NullRenderer;
static IGraphBuilder *graph;
static ISampleGrabber *grabber;
static IMediaControl *control;
static SRWLOCK lock=SRWLOCK_INIT;
static BYTE latest[4*1024*1024], image[sizeof latest];
static DWORD bytes, sequence;
static ULONGLONG arrived;

/* 不调用摄像头设置、云台或镜头控制。两个同型号设备同时存在也拒绝。 */
static IBaseFilter *find_camera(void) {
    ICreateDevEnum *catalog=NULL;
    IEnumMoniker *list=NULL;
    IMoniker *item=NULL, *target=NULL;
    IBaseFilter *camera=NULL;
    int matches=0;
    CHECK(CoCreateInstance(&CLSID_SystemDeviceEnum,NULL,CLSCTX_INPROC_SERVER,
                            &IID_ICreateDevEnum,(void **)&catalog));
    if (ICreateDevEnum_CreateClassEnumerator(catalog,&CLSID_VideoInputDeviceCategory,
                                             &list,0)!=S_OK) goto done;
    HRESULT next;
    while ((next=IEnumMoniker_Next(list,1,&item,NULL))==S_OK) {
        IPropertyBag *bag=NULL;
        VARIANT val;
        VariantInit(&val);
        if (SUCCEEDED(IMoniker_BindToStorage(item,NULL,NULL,&IID_IPropertyBag,(void **)&bag)) &&
            SUCCEEDED(IPropertyBag_Read(bag,L"DevicePath",&val,NULL)) &&
            V_VT(&val)==VT_BSTR && V_BSTR(&val)) {
            WCHAR *path=V_BSTR(&val);
            UINT len=SysStringLen(path);
            if (len>0 && len<512 && len==(UINT)lstrlenW(path)) {
                BYTE lower[512];
                for (UINT i=0;i<len;i++) {
                    WCHAR c=path[i];
                    lower[i]=c>127?'?':(BYTE)((c>='A' && c<='Z')?c+32:c);
                }
                lower[len]=0;
                if (strstr((char *)lower,"vid_05a3&pid_9230")) {
                    ++matches;
                    if (!target && same_sha(lower,len,
                       "11f07053c12437278bc904e8070c43af8be0eb19a683aff728495607b54ff8d7")) {
                        target=item; IMoniker_AddRef(target);
                    }
                }
            }
        }
        VariantClear(&val); RELEASE(bag); RELEASE(item);
    }
    if (next==S_FALSE && matches==1 && target)
        CHECK(IMoniker_BindToObject(target,NULL,NULL,&IID_IBaseFilter,(void **)&camera));
done:
    RELEASE(target); RELEASE(item); RELEASE(list); RELEASE(catalog);
    return camera;
}

/* 回调只保留最近一张独立 JPEG。帧编号保证停流时不会填入重复样本。 */
static HRESULT WINAPI cb_query(ISampleGrabberCB *self,REFIID id,void **out) {
    if (!out) return E_POINTER;
    *out=NULL;
    if (!IsEqualGUID(id,&IID_IUnknown) && !IsEqualGUID(id,&IID_ISampleGrabberCB))
        return E_NOINTERFACE;
    *out=self; return S_OK;
}
/* 回调是进程生命周期内的静态对象，无提前释放风险。 */
static ULONG WINAPI cb_ref(ISampleGrabberCB *self) { (void)self; return 2; }
static ULONG WINAPI cb_release(ISampleGrabberCB *self) { (void)self; return 1; }
static HRESULT WINAPI cb_sample(ISampleGrabberCB *self,double t,IMediaSample *sample) {
    (void)self; (void)t; (void)sample; return E_NOTIMPL;
}
static HRESULT WINAPI cb_buffer(ISampleGrabberCB *self,double t,BYTE *data,LONG n) {
    (void)self; (void)t;
    if (!data || n<4 || (size_t)n>sizeof latest || data[0]!=0xff || data[1]!=0xd8)
        return S_OK;
    AcquireSRWLockExclusive(&lock);
    arrived=GetTickCount64();
    memcpy(latest,data,(size_t)n); bytes=(DWORD)n; ++sequence;
    ReleaseSRWLockExclusive(&lock);
    return S_OK;
}
static ISampleGrabberCBVtbl methods={cb_query,cb_ref,cb_release,cb_sample,cb_buffer};
static ISampleGrabberCB callback={&methods};

static BOOL format_ok(const AM_MEDIA_TYPE *mt) {
    if (!IsEqualGUID(&mt->majortype,&MEDIATYPE_Video) ||
        !IsEqualGUID(&mt->subtype,&MEDIASUBTYPE_MJPG) ||
        !IsEqualGUID(&mt->formattype,&FORMAT_VideoInfo) ||
        !mt->pbFormat || mt->cbFormat<sizeof(VIDEOINFOHEADER)) return FALSE;
    const VIDEOINFOHEADER *v=(const VIDEOINFOHEADER *)mt->pbFormat;
    return v->bmiHeader.biWidth==1920 && v->bmiHeader.biHeight==1080 &&
           v->AvgTimePerFrame>=330000 && v->AvgTimePerFrame<=337000;
}
static void free_media(AM_MEDIA_TYPE *mt) {
    if (mt->pbFormat) CoTaskMemFree(mt->pbFormat);
    RELEASE(mt->pUnk);
}
static BOOL set_format(IPin *pin) {
    IAMStreamConfig *config=NULL;
    int count=0, size=0;
    BOOL ok=FALSE;
    BYTE caps[1024];
    CHECK(IPin_QueryInterface(pin,&IID_IAMStreamConfig,(void **)&config));
    CHECK(IAMStreamConfig_GetNumberOfCapabilities(config,&count,&size));
    if (count<1 || count>2048 || size<1 || (UINT)size>sizeof caps) goto done;
    for (int i=0;i<count && !ok;i++) {
        AM_MEDIA_TYPE *mt=NULL;
        if (IAMStreamConfig_GetStreamCaps(config,i,&mt,caps)==S_OK && mt) {
            ok=format_ok(mt) && IAMStreamConfig_SetFormat(config,mt)==S_OK;
            free_media(mt); CoTaskMemFree(mt);
        }
    }
done:
    RELEASE(config);
    return ok;
}

static BOOL start_video(void) {
    /* 只直连采集源、Sample Grabber 和 Null Renderer，拒绝自动插入额外滤镜。 */
    IBaseFilter *cam=find_camera(), *tap=NULL, *sink=NULL;
    ICaptureGraphBuilder2 *builder=NULL;
    IPin *source=NULL, *input=NULL, *output=NULL, *end=NULL;
    BOOL ok=FALSE;
    AM_MEDIA_TYPE mt={0};
    if (!cam) goto done;
    CHECK(CoCreateInstance(&CLSID_FilterGraph,NULL,CLSCTX_INPROC_SERVER,
                           &IID_IGraphBuilder,(void **)&graph));
    CHECK(CoCreateInstance(&CLSID_CaptureGraphBuilder2,NULL,CLSCTX_INPROC_SERVER,
                           &IID_ICaptureGraphBuilder2,(void **)&builder));
    CHECK(ICaptureGraphBuilder2_SetFiltergraph(builder,graph));
    CHECK(IGraphBuilder_AddFilter(graph,cam,L"CAM-001"));
    CHECK(ICaptureGraphBuilder2_FindPin(builder,(IUnknown *)cam,PINDIR_OUTPUT,
                                      &PIN_CATEGORY_CAPTURE,&MEDIATYPE_Video,TRUE,0,&source));
    if (!set_format(source)) goto done;
    CHECK(CoCreateInstance(&CLSID_SampleGrabber,NULL,CLSCTX_INPROC_SERVER,
                           &IID_IBaseFilter,(void **)&tap));
    CHECK(IBaseFilter_QueryInterface(tap,&IID_ISampleGrabber,(void **)&grabber));
    CHECK(CoCreateInstance(&CLSID_NullRenderer,NULL,CLSCTX_INPROC_SERVER,
                           &IID_IBaseFilter,(void **)&sink));
    CHECK(IGraphBuilder_AddFilter(graph,tap,L"MJPEG"));
    CHECK(IGraphBuilder_AddFilter(graph,sink,L"Null"));
    AM_MEDIA_TYPE wanted={0};
    wanted.majortype=MEDIATYPE_Video; wanted.subtype=MEDIASUBTYPE_MJPG;
    wanted.formattype=FORMAT_VideoInfo;
    CHECK(ISampleGrabber_SetMediaType(grabber,&wanted));
    CHECK(ICaptureGraphBuilder2_FindPin(builder,(IUnknown *)tap,PINDIR_INPUT,NULL,NULL,TRUE,0,&input));
    CHECK(ICaptureGraphBuilder2_FindPin(builder,(IUnknown *)tap,PINDIR_OUTPUT,NULL,NULL,TRUE,0,&output));
    CHECK(ICaptureGraphBuilder2_FindPin(builder,(IUnknown *)sink,PINDIR_INPUT,NULL,NULL,TRUE,0,&end));
    CHECK(IGraphBuilder_ConnectDirect(graph,source,input,NULL));
    CHECK(IGraphBuilder_ConnectDirect(graph,output,end,NULL));
    CHECK(ISampleGrabber_GetConnectedMediaType(grabber,&mt));
    if (!format_ok(&mt)) goto done;
    CHECK(ISampleGrabber_SetCallback(grabber,&callback,1));
    CHECK(IGraphBuilder_QueryInterface(graph,&IID_IMediaControl,(void **)&control));
    CHECK(IMediaControl_Run(control));
    ok=TRUE;
done:
    free_media(&mt);
    RELEASE(source); RELEASE(input); RELEASE(output); RELEASE(end);
    RELEASE(sink); RELEASE(tap); RELEASE(builder); RELEASE(cam);
    return ok;
}

#if WIN_ID == 6
#include "record.h"
#endif

static UINT task(void) {
    /* 持久规则只覆盖启动器。打开硬件需当次现场确认，默认按钮为“否”。 */
#if WIN_ID == 5
    const WCHAR *title=L"WIN-005  CAM-001 预览  ·  最多 5 分钟  ·  Q / Esc 停止";
    const WCHAR *question=L"现在打开 CAM-001 进行实时预览？不写入图像，不连接机械臂。";
#else
    const WCHAR *title=L"WIN-006  CAM-001 静态采集  ·  10 Hz × 5 秒  ·  Q / Esc 停止";
    const WCHAR *question=L"现在采集 CAM-001 图像并写入 F 盘？最多 50 帧，不连接机械臂。";
#endif
    if (MessageBoxW(NULL,question,title,MB_YESNO|MB_DEFBUTTON2|MB_ICONQUESTION|MB_SETFOREGROUND)
        !=IDYES) return 30;
    if (FAILED(CoInitializeEx(NULL,COINIT_APARTMENTTHREADED))) return 31;
    UINT code=32;
    if (!open_window(title)) goto done;
#if WIN_ID == 6
    if (!prepare_folder()) { code=33; goto done; }
#endif
    if (!start_video()) { code=34; goto done; }
    DWORD consumed=0;
    ULONGLONG started=GetTickCount64(), last=started;
    code=0;
    for (;;) {
        pump();
        if (stop) break;
        ULONGLONG now=GetTickCount64();
        if (now-last>(consumed?3000:15000)) { code=35; break; }
#if WIN_ID == 5
        if (now-started>=300000) break;
#else
        if (first_tick && now-first_tick>=5000) break;
#endif
        DWORD n=0;
        AcquireSRWLockShared(&lock);
        if (sequence!=consumed) {
            n=bytes; consumed=sequence; last=arrived;
            memcpy(image,latest,n);
        }
        ReleaseSRWLockShared(&lock);
        if (n) {
            if (!decode(image,n,1920,1080)) { code=36; break; }
#if WIN_ID == 6
            if (!save_slot(last,consumed,n)) { code=37; break; }
#endif
        }
        MsgWaitForMultipleObjects(0,NULL,FALSE,8,QS_ALLINPUT);
    }
done:
    if (control) IMediaControl_Stop(control);
    if (grabber) ISampleGrabber_SetCallback(grabber,NULL,1);
    RELEASE(control); RELEASE(grabber); RELEASE(graph);
#if WIN_ID == 6
    if (!finish_folder(code==0 && !stop) && !code) code=38;
#endif
    close_window(); CoUninitialize();
    return code;
}
