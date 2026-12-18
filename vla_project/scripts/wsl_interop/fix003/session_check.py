"""用两次独立 Codex app-server 启动验证实际用户规则。无外部模型、无审批应答。

本机回环仅为 Responses 测试替身，给出两次预定的 WIN-001 请求。
真正的配置合并、权限判断、shell 执行、Windows 输出均来自 Codex 自己的事件。
不发送、保存请求内容，不指定权限覆盖，不使用 thread/shellCommand。
"""
import os
import sys
import json
import time
import threading
import subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from uuid import uuid4

CLI = "/home/robotuser/.nvm/versions/node/v24.22.3/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex"
CWD = "/home/robotuser/roarm_ws"
ACTION = "/home/robotuser/.codex/roarm-windows/v1/WIN-001"

def require(condition,reason):
    if not condition: raise RuntimeError(reason)

def send_item(step,kind):
    if step > 2:
        return dict(id="msg_final",type="message",status="completed",role="assistant",
                    content=[dict(type="output_text",text="END",annotations=[])])
    tag=str(step)
    if kind=="exec":
        return dict(id="ct_"+tag,type="custom_tool_call",status="completed",call_id="call_"+tag,
                    name="exec",input='text(await tools.exec_command({cmd:"'+ACTION+'",login:false}))')
    args={"exec_command":{"cmd":ACTION,"login":False,"yield_time_ms":10000},
          "shell_command":{"command":ACTION,"login":False},
          "shell":{"command":[ACTION]}}[kind]
    return dict(id="fc_"+tag,type="function_call",status="completed",call_id="call_"+tag,
                name=kind,arguments=json.dumps(args))

class LocalFixture(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        if self.path!=self.server.route+"/responses" or self.server.step>=3:
            self.send_error(404); return
        n=int(self.headers.get("Content-Length",0))
        if not 0<n<=16777216:
            self.send_error(413); return
        data=self.rfile.read(n)
        # 只识别可用工具名，不记录提示词、头或配置。压缩请求按默认工具处理。
        if self.server.step==0 and data.startswith(b"{"):
            available={t.get("name") for t in json.loads(data).get("tools",[])}
            for name in ("exec_command","shell_command","shell","exec"):
                if name in available:
                    self.server.kind=name
                    break
        self.server.step+=1
        step=self.server.step
        item=send_item(step,self.server.kind)
        rid="resp_local_"+str(step)
        events=[
            dict(type="response.created",response=dict(id=rid,status="in_progress")),
            dict(type="response.output_item.added",output_index=0,item=item),
            dict(type="response.output_item.done",output_index=0,item=item),
            dict(type="response.completed",response=dict(id=rid,status="completed",output=[item]))]
        stream=b"".join(b"data: "+json.dumps(e).encode()+b"\n\n" for e in events)
        self.send_response(200)
        self.send_header("Content-Type","text/event-stream")
        self.send_header("Content-Length",str(len(stream)))
        self.end_headers()
        self.wfile.write(stream)

def session():
    # 不沿用代理，也不继承 API 密钥、脚本注入变量或父会话标识。
    env={key:os.environ[key] for key in ("HOME","USER","LANG","SHELL","WSL_INTEROP",
         "WSL_DISTRO_NAME","CODEX_HOME") if key in os.environ}
    env.update(PATH="/usr/local/bin:/usr/bin:/bin",NO_PROXY="127.0.0.1",NO_COLOR="1")
    srv=HTTPServer(("127.0.0.1",0),LocalFixture)
    srv.step=0
    srv.kind="exec_command"
    srv.route="/"+uuid4().hex+"/v1"
    url="http://127.0.0.1:"+str(srv.server_port)+srv.route
    thread=threading.Thread(target=srv.serve_forever,daemon=True)
    thread.start()
    # 仅为本次进程选择无认证测试提供方；不改变用户模型、规则、沙箱、审批或项目。
    opts=['model_provider="roarm_test"',
          'model_providers.roarm_test={name="RoArm local test",base_url="'+url+
          '",wire_api="responses",requires_openai_auth=false,supports_websockets=false,request_max_retries=0,stream_max_retries=0}']
    cmd=[CLI,"--no-daemon","-C",CWD,"app-server","--strict-config","--stdio"]
    for opt in opts: cmd+=["-c",opt]
    p=subprocess.Popen(cmd,env=env,cwd=CWD,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL,text=True)
    timer=threading.Timer(60,p.kill)
    timer.start()
    seen=[]
    def post(i,method,params):
        m=dict(method=method,params=params)
        if i is not None: m["id"]=i
        print(json.dumps(m),file=p.stdin,flush=True)
    def read(i):
        for line in p.stdout:
            msg=json.loads(line)
            if "method" in msg and "id" in msg:
                # 出现任何审批请求都失败，绝不自动批准。
                raise RuntimeError("server request: "+msg["method"])
            if i is not None and msg.get("id")==i:
                require("result" in msg,"RPC error "+str(i)+" "+
                        str(msg.get("error",{}).get("code")))
                return msg["result"]
            method=msg.get("method")
            params=msg.get("params",{})
            if method=="item/completed":
                item=params.get("item",{})
                if item.get("type")=="commandExecution":
                    output=(item.get("aggregatedOutput") or "").strip()
                    seen.append(dict(exact_command=ACTION in item["command"],
                                     exit_code=item.get("exitCode"),ok=output=="WINDOWS_OK",
                                     status=item.get("status")))
                if item.get("type")=="guardianApprovalReview":
                    raise RuntimeError("approval review observed")
            if method=="turn/completed":
                return params["turn"]["status"]
        raise RuntimeError("server closed: "+str((p.poll(),srv.step,srv.kind,seen)))
    try:
        post(1,"initialize",{"clientInfo":{"name":"roarm_verification","version":"1.0"}})
        read(1); post(None,"initialized",{})
        post(2,"config/read",{"includeLayers":True,"cwd":CWD})
        config=read(2)
        effective=config["config"]
        require(effective.get("model_provider")=="roarm_test","local test endpoint not active")
        require(effective["sandbox_mode"]=="workspace-write" and
                effective["approval_policy"]=="on-request","config mismatch")
        post(3,"thread/start",{"cwd":CWD,"ephemeral":True})
        start=read(3)
        require(start["modelProvider"]=="roarm_test" and start["approvalPolicy"]=="on-request"
                and start["sandbox"]["type"]=="workspaceWrite","thread mismatch")
        tid=start["thread"]["id"]
        post(4,"turn/start",{"threadId":tid,"input":[{"type":"text",
             "text":"Local WIN-001 interop test only. No device access."}]})
        read(4)
        status=read(None)
        result=dict(thread=tid[:8]+"…"+tid[-6:],pid=p.pid,policy=start["approvalPolicy"],
            sandbox=start["sandbox"]["type"],reviewer=start["approvalsReviewer"],
            requests=srv.step,tool=srv.kind,approvals=0,commands=seen,status=status)
        print(json.dumps(result,ensure_ascii=False),flush=True)
        require(status=="completed" and srv.step==3 and len(seen)==2 and all(
            x["exact_command"] and x["exit_code"]==0 and x["status"]=="completed" and x["ok"]
            for x in seen),"did not observe exactly two successful WIN-001 events")
        return tid
    finally:
        timer.cancel()
        p.stdin.close()
        try: p.wait(timeout=5)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        srv.shutdown(); srv.server_close(); thread.join(2)

if __name__=="__main__":
    require(len(sys.argv)==1 and Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))==
            Path("/home/robotuser/.codex"),"requires the active user configuration, no arguments")
    require(session()!=session(),"same thread")
