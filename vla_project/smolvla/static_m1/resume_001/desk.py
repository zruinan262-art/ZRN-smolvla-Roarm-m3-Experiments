"""复用 002 中文示教台的图标、排版、曲线组件和可旋转的三维投影。删除模拟布景和控制端。"""
from pathlib import Path
from inventory import ACTIVE_XYWH

ROOT = Path(__file__).resolve().parent
STATION = ROOT.parents[1] / 'teach_mock'


def render():
    desk = (STATION / 'desk.html').read_text(encoding='utf8')
    js = (STATION / 'desk.js').read_text(encoding='utf8')
    html = (ROOT / 'live.html').read_text(encoding='utf8')
    live = (ROOT / 'live.js').read_text(encoding='utf8')
    # 原 002 投影中的模拟红球和左筐没有现场依据，实机视图中仅保留关节与坐标系。
    scene = js[js.index('function scene(){'):js.index('function scale(){')]
    scene = scene[:scene.index(' const [bx,by,bz]')] + scene[scene.index(' const path=rows'):]
    scene = scene[:scene.index(' const ball=')] + scene[scene.index(' for(const [a,b,i]'):]
    scene = scene.replace(' if(!behind)drawBall();', '').replace('function scene(){', 'function scene(){if(!rows.length)return;')
    scene = scene.replace('const corners=[[-58,-163,0],[427,-163,0],[427,163,0],[-58,163,0]];',
                          'const corners=[[-100,-180,0],[400,-180,0],[400,180,0],[-100,180,0]];')
    gfx = js[js.index('function ctx('):js.index('const extent=')]
    labels = 'const axes=' + js.split('fps=D.fps,axes=')[1].split('const local=')[0]
    code = live.replace('__PLOTS__', labels + gfx + scene).replace('__ACTIVE_XYWH__', ','.join(map(str, ACTIVE_XYWH)))
    page = html.replace('__STYLE__', desk.split('<style>')[1].split('</style>')[0])
    page = page.replace('__ICON__', '<svg ' + desk.split('<svg ')[1].split('</svg>')[0] + '</svg>')
    page = page.replace('__LIVE__', code)
    for needle in ('navigator.serial', 'getUserMedia', 'WebSocket', 'drawBall', 'basket_mm',
                   'ball_mm', 'SYNTHETIC_TEST', 'sendCommand', '__LIVE__', '__PLOTS__'):
        if needle in page:
            raise ValueError('模板含非观测通道 ' + needle)
    return page.encode('utf8')
