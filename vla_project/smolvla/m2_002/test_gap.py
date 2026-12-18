import whole, tempfile
from sync_control import Continuous, Episode, e, MS
from types import SimpleNamespace
from unittest.mock import patch
from reader import StreamTrial
x=object.__new__(Continuous)
x.device=SimpleNamespace(reader=SimpleNamespace(target=None))
x.req=[{"tx_ns":0}]
x.raw=bytearray()
x.monitor=SimpleNamespace()
x.receipt={"skipped":[{"slot":0,"reason":"DEADLINE","ns":222*MS}]}
x.now=lambda:402*MS
with patch.object(StreamTrial,"exchange") as mock:
    x.exchange(None,1,400*MS)
    mock.assert_called_once()
print("GAP_RETAINED")
