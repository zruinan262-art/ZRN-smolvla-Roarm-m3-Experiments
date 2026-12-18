"""合成对照，按实测块长注入错误位，绝不补写真实报文。"""
from setup07 import *
from test_fix import Tape,packet
assert os.name!="nt"
blocks=read(SESSION/"handle.json")["reader"]["blocks"]
results=[]
for error in (2,0):
    data=packet(323)
    d=Tape(data)
    d.pieces=[data[b["offset"]:b["offset"]+b["size"]] for b in blocks]+[data[321:]]
    d.queues=lambda h:dict(errors=error if len(d.reader.raw)==321 else 0,rx_pending=2 if len(d.reader.raw)==321 else 0,tx_pending=0)
    try:
        assert d.consume()["valid"] and not error
    except RuntimeError as exc:
        assert str(exc)=="COM_ERROR" and error and len(d.reader.raw)==321
    assert len(d.tx)==1 and len(d.trial.observed)==int(not error)
    results.append(dict(injected=error,valid=len(d.trial.observed),raw=len(d.reader.raw)))
print(results)
put(CHECK/"fault-replay.json",dict(kind=SYN,real_opens=0,tests=results))
