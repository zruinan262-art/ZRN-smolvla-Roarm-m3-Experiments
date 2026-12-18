"""Read historical records and board schematic evidence. No port or live device access."""
from static_read import BASE,SCOPE,PROJECT,sha,check,read,save
from pathlib import Path
import re,json,collections
def build():
    f=Path('/mnt/f/VLA_Resources/RoArm-M3-S')
    u=f/'Offline/M3S-USB-001'
    earlier=u/'05-acceptance.json'
    p=read(earlier)
    h=u/'serial-t604-20261217-163944-790358.jsonl'
    q=[json.loads(s) for s in h.read_text(encoding='utf-8-sig').splitlines()]
    before=next(row for row in q if row['event']=='before_send')
    cnt=collections.Counter(re.findall(r'Servo ID:(\d+) status: failed\.',before['text']))
    check(p['MatchingDeviceId'].upper()==r'USB\VID_10C4&PID_EA60' and
          p['PortName']=='COM4' and p['Service']=='silabser','HISTORICAL_TARGET')
    schematic=f/'Official/schematics/General_Driver_for_Robots.pdf'
    check(sha(schematic)=='dab698578c1b75bdf72a5ade4bada2d9f5a5da54f37737e1f41b0b2c59b9ce8a','CIRCUIT_SOURCE')
    check(cnt=={'16':6,'17':6},'EARLIER_DATA')
    fw=f/'Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example'
    code=fw/'RoArm-M3_example.ino'
    lines=code.read_text().splitlines()
    check('RoArmM3_moveInit();' in lines[120] and any('missionPlay("boot", 1)' in s for s in lines),'BOOT_CODE')
    last=BASE/'checks'
    d=dict(**SCOPE,id=PROJECT,risk='PAUSED_BEFORE_SERIAL_OPEN',
      source_timestamp=read(earlier)['Time'],historical_only=True,
      archived_device={k:p[k] for k in ('PortName','MatchingDeviceId','Service','DriverVersion')},
      old_failure_status=dict(when=before['time'],before_previous_send=True,seconds=before['seconds'],
                              axes_failed_events=dict(cnt),current_health='NOT_VERIFIED'),
      windows_current_probe=(last/'windows-live.err').read_text().strip(),windows_exit=int((last/'windows-live.exit').read_text()),
      actual_board_version='NOT_VERIFIED',serial_open_resets_board='POSSIBLE_NOT_TESTED',
      schematic='General Driver for Robots. U11 CP2102N pin 28 DTR and pin 24 RTS to VT1/VT2, #EN/IO0. Logic DTR=1 RTS=0 shows RST=0.',
      startup='Firmware sample RoArmM3_moveInit then boot mission. No reset trial allowed.',
      ws_sample_interval_ms=1000,real_feedback_rate='NOT_VERIFIED',autoconnect=False,
      source_hashes={str(x):sha(x) for x in (schematic,code,fw/'RoArm-M3_module.h',fw/'http_server.h',
                    fw/'RoArm-M3_config.h',earlier,h,last/'circuit.png')})
    save(last/'preflight.json',d)
if __name__=='__main__':build()
