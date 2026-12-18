"""RX06-FIX-001 专用实验上下文，复用已归档 M1 实现，不改写前一轮输入或凭据。"""
import sys
import os
from pathlib import Path

HOME=Path(__file__).resolve().parent
LEGACY=HOME.parent/"rx06_08"
sys.path.insert(0,str(LEGACY))
from joint import (rx,require,read,put,sha,create,Stamp,Model,check_config,
                   PERIOD,COUNT,MS,REAL,SYN,BASE,ROI_SHA,ACTIVE_XYWH,
                   RX05,SITE as PREV,SESSION as OLD,WIRE,hz)
sys.path.insert(0,str(HOME))
ID="M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001"
SITE=BASE/"static/rx06-fix-001-20261217T152209Z"
CHECK=SITE/"checks"
SESSION=SITE/"one-connection"
DATA=SESSION/"data"
PLAN=CHECK/"verified.json"
PERMIT=SITE/"onsite.json"
PREV_DIGEST="c2e0ad269061e32b04af96821cf717af8e7b3035d0300db462a8e73d783bfe2c"
