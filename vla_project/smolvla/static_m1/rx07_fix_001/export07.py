"""只读导出本轮关口后的数据。"""
from setup07 import *
import export_fix
export_fix.viewer=lambda *args:label(livefix.viewer(*args))
export_fix.export()
