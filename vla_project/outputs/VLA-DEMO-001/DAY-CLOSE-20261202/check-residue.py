"""Read local process names and sockets; never emit full process arguments."""
from pathlib import Path
import re
import subprocess

root=Path('vla_project/outputs/VLA-DEMO-001')
known_ports=set()
known_domains=set()
for p in root.rglob('command.log'):
    content=p.read_text(errors='replace')
    known_ports.update(re.findall(r'GAZEBO_MASTER_PORT=(\d+)',content))
    known_domains.update(int(n) for n in re.findall(r'(?:ROS_DOMAIN_ID|ROARM_SIM_DOMAIN)=(\d+)',content))
known_ports.update({'11457','11549'})
pattern=re.compile(r'^(gazebo|gzserver|gzclient|rviz2|ros2|move_group|robot_state_pub|robot_state_publisher|ros2_control_no|ros2_control_node|joint_state_pub|controller_mana|controller_manager|spawner)$')
python_scripts={'bench_probe.py','physical.py','pinch.py','micro.py','empty.py',
                'sim009.py','capture_sim.py','route_c_gazebo.py','observe.py','run_empty.sh','policy_server.py'}
hits=set()
for p in Path('/proc').glob('[0-9]*'):
    try:
        comm=(p/'comm').read_text().strip()
        if pattern.fullmatch(comm):
            hits.add((p.name,comm))
        elif comm.startswith(('python','bash','timeout')):
            argv=(p/'cmdline').read_bytes().split(b'\0')
            for arg in argv[1:]:
                a=arg.decode(errors='replace')
                name=Path(a).name
                if name in python_scripts and ('roarm_ws/vla_project/' in a or 'roarm_m3_sim/' in a):
                    hits.add((p.name,name))
    except (OSError, PermissionError):
        continue
line_ends=[r.split()[3].rsplit(':',1)[-1] for r in subprocess.check_output(['ss','-lntH'],text=True).splitlines()]
print('Matched processes (PID and approved name):',sorted(hits))
print('Recorded project Gazebo ports checked:',len(known_ports))
print('Matching TCP listeners:',sorted(known_ports.intersection(line_ends)))

# Check DDS well-known port ranges for trial domains identifiable in the logs.
udp_ports={int(x) for line in subprocess.check_output(['ss','-lunH'],text=True).splitlines()
           if (x:=line.split()[3].rsplit(':',1)[-1]).isdigit()}
dds_ranges={port for domain in known_domains for port in range(7400+250*domain,7650+250*domain)}
print('Logged DDS domains checked:',len(known_domains))
print('Matching UDP bound ports in standard DDS ranges:',sorted(udp_ports&dds_ranges))
