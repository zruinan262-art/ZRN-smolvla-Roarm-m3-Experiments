"""Generate a local read-only view from the existing 002 station, no connection from the page."""
from static_read import *
def prepare_ui():
    desk=(STATION/'desk.html').read_text(encoding='utf8')
    js=(STATION/'desk.js').read_text(encoding='utf8')
    parts={'style':desk.split('<style>')[1].split('</style>')[0],
           'icon':'<svg '+desk.split('<svg ')[1].split('</svg>')[0]+'</svg>',
           'transport':desk[desk.index('<div class="transport">'):desk.index('<div class="timebar">')],
           'axes':'const axes='+js.split('fps=D.fps,axes=')[1].split('const local=')[0]}
    save(BASE/'windows'/'station_parts.json',parts)
    return parts
def render(run=None,power=None):
    if run is not None:
        proof,ui=verify(run)
    else:
        proof=dict(id=PROJECT,**SCOPE,kind="WAITING",pnp=None,episode=None,errors={},robot_connected=False,serial_status="PAUSED_RESET_RISK")
        ui=[]
    circuit=read(BASE/'checks'/'preflight.json')
    failed=circuit['old_failure_status']
    history='2026 年 12 月 17 日 16:39 的历史串口记录显示，发送指令前的 1.2 秒内，16、17 号舵机分别出现 '+str(failed['axes_failed_events']['16'])+' 次和 '+str(failed['axes_failed_events']['17'])+' 次反馈失败。'
    onsite=BASE/'checks'/'onsite.json'
    if onsite.is_file():
        proof["field_report"]=read(onsite)
        if proof["field_report"]["main_power_switch"]=="OFF" and proof["field_report"]["usb_type_c"]=="CONNECTED":
            power=power or "关 · 21:40 用户报告"
    facts=dict(power=power or '现场未核实',history=history,proof=proof,trials=ui)
    parts=read(BASE/'windows'/'station_parts.json')
    page=(ROOT/'view.html').read_text(encoding='utf8')
    script=(ROOT/'view.js').read_text(encoding='utf8').replace('__AXES__',parts['axes'])
    for name in ('style','transport','icon'):
        page=page.replace('__'+name.upper()+'__',parts[name])
    page=page.replace('__JS__',script).replace('__DATA__',json.dumps(facts,ensure_ascii=False,allow_nan=False).replace('<',r'\u003c'))
    check('SYNTHETIC_TEST' not in page and 'fetch(' not in page and 'navigator.serial' not in page,'DEVICE_CONTROL_FORBIDDEN')
    save(OUT/'status.json',proof)
    temp=OUT/'index.writing'
    temp.write_text(page,encoding='utf8')
    os.replace(temp,OUT/'index.html')
    print('Static view:',OUT/'index.html')
    for result in ui:print(result['stat']['requested_hz'],'Hz verified frames',len(result['frames']))
    return facts
if __name__=='__main__':
    if os.name!='nt':prepare_ui()
    render(OBS/sys.argv[1] if sys.argv[1:] else None)
