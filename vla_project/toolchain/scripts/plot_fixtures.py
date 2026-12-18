import argparse
import csv
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import duckdb

JOINTS = ("base", "shoulder", "elbow", "wrist", "roll", "gripper")
CHANNELS = ("position", "velocity", "action")
COLORS = ("#437dd6", "#db6d32", "#21a176")


def save(output, name, rows):
    fields = ["time_s"] + [f"{joint}/{channel}" for joint in JOINTS for channel in CHANNELS]
    with (output/f"{name}.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        for i, (time, pos, act) in enumerate(rows):
            velocity = [0.0]*6
            if i:
                last_time, last_pos, _ = rows[i-1]
                velocity = [(p-old)/(time-last_time) for p,old in zip(pos,last_pos,strict=True)]
            writer.writerow([time, *(value for triple in zip(pos,velocity,act,strict=True) for value in triple)])
    doc=ET.Element("root")
    panel=ET.SubElement(doc,"tabbed_widget",name="Main Window",parent="main_window")
    for index,joint in enumerate(JOINTS):
        tab=ET.SubElement(panel,"Tab",{"tab_name":f"J{index+1} {joint}","containers":"1"})
        box=ET.SubElement(tab,"Container")
        split=ET.SubElement(box,"DockSplitter",orientation="-",count="3",sizes="0.333;0.334;0.333")
        for channel,color in zip(CHANNELS,COLORS,strict=True):
            area=ET.SubElement(split,"DockArea",name=channel)
            plot=ET.SubElement(area,"plot")
            ET.SubElement(plot,"curve",name=f"{joint}/{channel}",color=color)
    ET.SubElement(panel,"currentTabIndex",index="0")
    loaded=ET.SubElement(doc,"previouslyLoaded_Datafiles")
    info=ET.SubElement(loaded,"fileInfo",filename=f"{name}.csv",prefix="")
    plugin=ET.SubElement(info,"plugin",ID="DataLoad CSV")
    ET.SubElement(plugin,"parameters",time_axis="time_s",delimiter="0",skip_rows="0")
    ET.indent(doc)
    ET.ElementTree(doc).write(output/f"{name}.xml",encoding="utf-8",xml_declaration=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("parquet",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    synthetic = [(i/20,[math.sin(i/20+j) for j in range(6)],
                  [math.sin(i/20+j+0.05) for j in range(6)]) for i in range(201)]
    with duckdb.connect() as db:
        real = db.execute('SELECT timestamp, "observation.state", action FROM read_parquet(?) '
                          'WHERE episode_index=0 ORDER BY frame_index',[str(args.parquet)]).fetchall()
    save(args.output,"synthetic-six",synthetic)
    save(args.output,"demonstration-000",real)
