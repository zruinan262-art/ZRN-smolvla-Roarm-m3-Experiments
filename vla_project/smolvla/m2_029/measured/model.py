from geometry import *
rows=[]
def add(label,v,r,d,s,f,conf,note):
 rows.append(dict(zip(['项目','仿真值','实物或推导值','实物减模型','来源','文件与位置','可信度','影响或限制'],[label,v,r,d,s,f,conf,note])))
u='roarm_m3.urdf';meas='用户直尺/照片估算';cam='teach_mock/camera_mock.py';single='M2-029/cache/single.cpp'
add('world','右手系，+Z 上，米','球旁桌面 Z=0','基准一致','URDF 与用户',u+' 267–273','定义明确','水平原点和朝向未外参标定')
add('桌面顶面','Z=0，箱体 X[-45,520] Y[-420,380] 厚28','Z=0，范围未测','高度 0','Bullet 与用户',single+' 50,85–92','模型确定','有限桌面，不能任意平移')
add('base_link','URDF 70.100，运行 71.100','未测','—','支撑底面注册',u+' 269；'+cam+' 22,42–50','模型确定','基座坐标原点不是安装面')
add('基座承重面',0,'约 4','+4 假设',meas,'workspace.json / base_support','低','仅 TEST-1 使用')
add('桌面→肩轴 J2',H0,'约 134','+10.941',meas,cam+' 42–60；'+u+' 282','现场估算','对末端所有 Z 等量作用，TEST-2 和 7')
add('承重面→肩轴 J2',H0,'若基座差成立则 130','+6.941 条件值','134−4','measured/config.json','待确认','4+6.941=10.941，禁止二次补偿')
add('示例肩轴高度',126.06,'约 134','+7.94 仅作对照','原厂示例配置','RoArm-M3_config.h 101','基准可能不同','示例并非实际运行 URDF')
for i,j in enumerate(c.TREE.findall('joint')[1:7],1):
 o=j.find('origin');s=f"{j.get('name')}  xyz(mm) {np.round(xyz(o,'xyz')*1000,4).tolist()}  rpy(rad) {o.get('rpy')}  axis {j.find('axis').get('xyz')}"
 add('J'+str(i)+' 原点与映射',s,'回包 '+('bsetr'[i-1]+' rad' if i<6 else 'π−g rad'),'附加零偏 0，机械零位未知','URDF 与 T1051',u+' '+str([275,282,289,296,303,310][i-1])+'；RoArm-M3_module.h 624–662','计算链通过','物理零位需独立证据')
add('腕俯仰及滚转中心','J4=link4 原点，J5=link5 原点','未测','—','URDF',u+' 296,303','模型确定','世界位置随姿态，见 frames/*.npz')
add('夹爪转轴','link5 中 [0,18.821,52.035]','未独立测量','—','URDF',u+' 310','模型确定','附着点是轴线上的一个点')
for label,x,y,desc in [('可见伸出',z1-z0,44,'黑板边未确认，模型按分片局部 Z 范围'),('外形厚度',np.ptp(fixed[:,0]),20,'凸起及垫层包络，非均匀壁厚'),('横向宽度',np.ptp(fixed[:,1]),40,'局部 Y 包络，实测方向与附件待核'),('J6 轴到最前端投影',z1-pivot[2],64,'沿 link5 局部 Z，非欧氏距离')]:
 add('固定指 '+label,f'{x:.3f}',y,f'{y-x:+.3f}',meas,'link5.stl；m2_016/sim16.py 14–19；'+u+' 310','模型确定，端点对应性待核',desc)
add('活动指局部包络 XYZ',str(np.round(np.ptp(mov,axis=0),3).tolist()),'未测','—','原始网格','gripper_link.stl；'+u+' 254–264','模型确定','含根部，非有效伸出长度')
add('hand_tcp','link5 [0,0,115.428]','实际接触中心未测','—','URDF',u+' 317','定义确定','改参考点不改变实体')
add('夹持参考','两指特征点平均，闭合末与 TCP 相距中位 19.39','未测','—','历史参考点','m2_016/geometry16.py jaw','参考近似','未将其当实物球心')
for name,x,y in [('球直径',44,45),('球半径',22,22.5),('球顶',44,45),('球底',0,0),('球心高度',22,22.5),('皮筋额外抬升',0,0),('球心相对肩轴 Z',22-H0,-111.5)]:
 add(name,x,y,f'{y-x:+.3f}',meas+'及几何推导',single+' 60；design.json；measured/config.json','支撑无额外抬升由用户确认','球位 XY 未测，力学支撑与防滚未知')
for link in c.TREE.findall('link'):
 if link.find('visual') is None:continue
 for k in ('origin','geometry/mesh'):assert link.find('visual/'+k).attrib==link.find('collision/'+k).attrib
 assert np.allclose(xyz(link.find('visual/geometry/mesh'),'scale'),.001)
add('Visual / Collision','7 件同 STL、同原点、缩放 0.001','未确认实物版本','—','URDF',u+' 125–264','已核对','STL mm→m，反馈 rad，角度图才用 °')
add('求解器碰撞体','分段凸包，margin 0.10 mm','实体无数值余量','—','Bullet',single+' 67–75,85–109','源码核实','AABB 只粗筛。深度超过 0.15 mm 否决，另有顶点 Z<0.10 mm 补充保护，不相加')
add('夹爪及支架版本','原始七连杆，不含摄像头和支架','实机含新增支架','未知','设备记录','M2-024；URDF link 列表','附件差异已知','外形包络和受力挠曲未测')
writecsv('parameters.csv',rows);save(root/'parameters.json',rows)
print(len(rows),c.URDF)
