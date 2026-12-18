"""002.1 可复查的本地协议审计。只读固定原厂源码。隔离的算术测试不导入 SDK 或设备驱动。"""
from m2 import *
import ast
import html
import math
import random
import subprocess
from mock_axes import firmware_counts,wire,rad,U

OFFICIAL=Path("/mnt/f/VLA_Resources/RoArm-M3-S/Official")
FW=OFFICIAL/"firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example"
SDK=Path("/home/robotuser/vla_envs/waveshare/lib/python3.10/site-packages/roarm_sdk")
DOC=OFFICIAL/"documentation"
DOCS=["JSON-Command-Control.html","RoArm-M3-S_Python_UART_Communication_Control.html",
      "RoArm-M3-S_Python_HTTP_Request_Communication.html"]
FW_FILES=["RoArm-M3_config.h","RoArm-M3_module.h","RoArm-M3_example.ino","RoArm-M3_advance.h","json_cmd.h",
          "http_server.h","uart_ctrl.h","m3_web_page.h","esp_now_ctrl.h","files_ctrl.h"]
SDK_FILES=["common.py","roarm.py","generate.py","utils.py"]
FILES=[FW/x for x in FW_FILES]+[SDK/x for x in SDK_FILES]+[DOC/x for x in DOCS]
FILES += [ROOT/"m3s/readonly_state.py", ROOT/"m3s/phone_mirror/sender.js",ROOT/"m3s/phone_events.js",
          LEGACY/"coverage.json",LEGACY/"audit.json"]


def offline_math():
    # 只截取换算和限幅。每段都在操作驱动之前截断，不编译任何板端函数或厂商依赖。
    rows=(FW/"RoArm-M3_module.h").read_text().splitlines()
    formulas=[(307,309),(327,330),(354,355),(365,367),(377,379),(397,398)]
    config=(FW/"RoArm-M3_config.h").read_text().splitlines()
    segments=["\n".join(rows[a-1:b]) for a,b in formulas]
    check(not any(re.search(r'\bst\.|Serial|WritePos',s) for s in segments),"ARITHMETIC_ONLY")
    cxx=['#include <cmath>','#include <iostream>','using s16=short;','using namespace std;',
         '#define constrain(a,b,c) ((a)<(b)?(b):((a)>(c)?(c):(a)))',config[93],config[95],
         *rows[35:38],"int main(){double x[6]; while(cin>>x[0]>>x[1]>>x[2]>>x[3]>>x[4]>>x[5]){s16 goalPos[7]={};"]
    for k,s in enumerate(segments):
        cxx.append("{double radInput=x[%d];\n%s\n}"%(k,s))
    cxx.append("for(auto y:goalPos)cout<<y<<' ';cout<<'\\n';}}")
    exe=C/"arithmetic"
    subprocess.run(["g++","-std=c++17","-O2","-x","c++","-","-o",str(exe)],check=True,
                   input="\n".join(cxx),text=True,timeout=30)
    rng=random.Random(17)
    inputs=[[0.,0.,0.,0.,0.,math.pi]]
    inputs.extend([[rng.uniform(a,b) for a,b in
                   [(-3,3),(-1.45,1.45),(.03,2.94),(-1.45,1.45),(-3,3),(1.7,3.1)]] for i in range(256)])
    outside=[[math.pi,0.,0.,0.,0.,math.pi],[0.,0.,-.1,0.,0.,math.pi],[0.,0.,1.,0.,0.,0.]]
    text="".join(" ".join(map(str,x))+"\n" for x in inputs+outside)
    output=subprocess.run([str(exe)],input=text,text=True,capture_output=True,check=True,timeout=10)
    values=[list(map(int,s.split())) for s in output.stdout.splitlines()]
    check(values[:len(inputs)]==[firmware_counts(x) for x in inputs],"COUNT_MISMATCH")
    for row in outside:
        try:
            firmware_counts(row)
        except ValueError:
            continue
        raise AssertionError("UNSAFE_BOUNDARY")
    # 只在空命名空间中执行两个纯数值函数，检验 SDK 写入/读取是否分别反转一次。
    sdk=ast.parse((SDK/"common.py").read_text())
    fns=[x for x in sdk.body if isinstance(x,ast.FunctionDef)
         and x.name in ("handle_m3_joints_radian","handle_m3_feedback")]
    check(len(fns)==2 and all(not isinstance(n,(ast.Import,ast.ImportFrom)) for f in fns for n in ast.walk(f)),
          "SDK_FUNCTION_SCOPE")
    env={"math":math,"__builtins__":{}}
    exec(compile(ast.Module(body=fns,type_ignores=[]),"isolated_sdk_math","exec"),env)
    for x in inputs:
        physical=wire(x)
        cmd=env["handle_m3_joints_radian"]({},[*physical,123,7])
        q=[cmd[k] for k in ("base","shoulder","elbow","wrist","roll","hand")]
        restored=env["handle_m3_feedback"]([],dict(tit=0,**dict(zip("bsetrg",q))))[1:]
        check(max(abs(a-b) for a,b in zip(q,x))<1e-12 and
              max(abs(a-b) for a,b in zip(physical,restored))<1e-12 and
              [cmd["spd"],cmd["acc"]]==[123,7],"SDK_DOMAIN")
    return dict(tested=len(inputs),arithmetic_line_ranges=formulas,matched=True,
                sdk_gripper_round_trips=len(inputs),outside_rejected=len(outside),
                boundary_counts=values[-3:],physical_orientation="NOT_VERIFIED")


def main():
    files={str(x):dict(bytes=x.stat().st_size,sha256=sha(x)) for x in FILES}
    table={x.name:x.read_text(errors="replace") for x in FILES if x.parent in (FW,SDK,DOC)}
    static={
      "json_cmd.h":["CMD_JOINTS_RAD_CTRL 102","CMD_SERVO_RAD_FEEDBACK 105","CMD_CONSTANT_CTRL  123","CMD_INFO_PRINT 605"],
      "RoArm-M3_example.ino":["version: 0.84","Serial.begin(115200)","xQueueReceive","ws.textAll","prev_time >= 10",
                               "constantHandle();","RoArmM3_getPosByServoFeedback();","InfoPrint == 2"],
      "RoArm-M3_module.h":["Serial1.begin(1000000","SyncWritePosEx(servoID, 7","= 1051;","Serial.println(getInfoJsonString)",
                           "servoID - 11].status = false","void constantHandle","const_goal_base += const_spd","* 0.0005"],
      "RoArm-M3_config.h":["ARM_SERVO_MIDDLE_POS  2047","ARM_SERVO_POS_RANGE   4096","FB_INTERVAL_MS 1000",
                          "CMD_QUEUE_LEN 50","CMD_MAX_LEN 256","InfoPrint = 1;"],
      "http_server.h":["AsyncWebSocket ws","server.on(\"/js\"","Queue full","= -15;","ws.textAll"],
      "uart_ctrl.h":["case CMD_JOINTS_RAD_CTRL:","case CMD_SERVO_RAD_FEEDBACK:","case CMD_CONSTANT_CTRL:",
                     "xQueueSend(","case CMD_INFO_PRINT:","while (Serial.available()"],
      "m3_web_page.h":["function cmdSend(","\"T\": 123,","\"spd\": 10","new WebSocket("],
      "roarm.py":["while try_count < 10:","data = real_command","requests.get("],
      "common.py":["math.pi - command_data[5]","math.pi - data['g']","self.s.reset_input_buffer()"],
      "generate.py":["def joints_radian_get(","def joints_radian_ctrl("],
      "utils.py":["[0, 4096]","[0, 254]"]}
    anchors={}
    for name,tokens in static.items():
        lines=table[name].splitlines()
        hits=[[i+1 for i,line in enumerate(lines) if token in line] for token in tokens]
        check(all(hits),"RECHECK_SOURCE "+name+" "+str(hits))
        anchors[name]=dict(zip(tokens,hits))
    for name,patterns in zip(DOCS,[["CMD_CONSTANT_CTRL","CMD_JOINTS_RAD_CTRL","1051","步/秒"],["115200","1051"],["http"]]):
        body=html.unescape(re.sub('<[^<>]*>','',table[name]))
        check(all(x in body for x in patterns),"DOC_REVISION")
    check(re.search(r'void handleWsEvent\([^)]*\)\s*\{\s*\}',table["http_server.h"]),"WS_RECEIVER_CHANGED")
    cases=re.findall(r"^\s*case\s+(CMD_[A-Z0-9_]+)\s*:",table["uart_ctrl.h"],re.M)
    exported=[]
    stop_sites=[]
    for name in FW_FILES:
        for n,line in enumerate(table[name].splitlines(),1):
            if re.search(r'\bif\s*\(\s*StopFlag\s*\)',line):
                stop_sites.append([name,n])
            if re.search(r'\b(jsonInfoHttp|jsonFeedback|jsonInfoSend|Serial\.print|ws\.text).*?(goalPos\b|const_goal_\w+)',line):
                exported.append([name,n])
    check(not exported and len(cases)>30,"REVIEW_DISPATCH")
    a=read(LEGACY/"audit.json")["sessions"][0]
    out=dict(**FLAGS,id=ID+".1",firmware_example="0.84",installed_firmware="NOT_VERIFIED",
             reviewed_sources=files,lines=anchors,dispatch_names=cases,visible_goal_exports=exported,
             stop_flag_checks=stop_sites,internal_target_read="NO_DIRECT_PUBLIC_INTERFACE_FOUND_IN_REVIEWED_VERSION",
             official_sources=["https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/",
               "https://docs.waveshare.net/RoArm-M3/Precautions-Before-Use/"],
             historical_only=dict(images=a["camera"]["samples"],states=a["feedback"]["samples"],
               feedback_hz=a["feedback"]["effective_hz"],real_training_labels=a["sent_action_rows"]),
             state_axes=list("bsetrg"),test=offline_math())
    fresh(OUT/"protocol.json",out)
    print("PASS",len(cases),"command cases",stop_sites,out["test"])


if __name__=="__main__":
    main()
