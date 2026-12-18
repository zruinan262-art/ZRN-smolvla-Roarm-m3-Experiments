"""Generate one synthetic 720p session, verify both models and create deliverables."""
import hashlib
from pathlib import Path
import subprocess
import sys
import zipfile

import cv2
import numpy as np

from board import make_board
from fit import ROOT
from target import SIZE, SQUARE_M, corners


def fixture(session, size=SIZE):
    width, height = size
    k = np.array([[.5625*width, 0, width/2], [0, 715*height/720, height/2], [0, 0, 1]])
    rng = np.random.default_rng(171)
    cv2.setNumThreads(2)
    for index in range(29):
        subset = 'train' if index < 23 else 'validation'
        directory = session/subset
        directory.mkdir(parents=True, exist_ok=True)
        grid = np.full((height, width), 180, np.uint8)
        r = rng.uniform(-.30, .30, size=3)
        t = np.array([-.08+((index%3)-1)*.138, -.05+((index//3%3)-1)*.076,
                      .43+rng.uniform(-.02, .125)])
        for row in range(-2, 7):
            for col in range(-2, 10):
                xyz = np.array([[col, row, 0], [col+1,row,0],
                                [col+1,row+1,0], [col,row+1,0]], np.float64)*SQUARE_M
                uv = cv2.projectPoints(xyz, r, t, k, np.array([-.15, .04, 0., 0., 0.]))[0]
                color = 245 if min(row,col) == -2 or row == 6 or col == 9 or (row+col)%2 else 15
                cv2.fillConvexPoly(grid, np.round(uv.reshape(-1,2)*16).astype(np.int32),
                                   color, cv2.LINE_AA, shift=4)
        if not cv2.imwrite(str(directory/f'{index:03d}.png'), grid):
            raise OSError('synthetic image write failed')
        if index == 4:
            assert corners(grid, live=True).shape == (54, 2)


def main():
    ROOT.mkdir(exist_ok=True)
    board = ROOT/'CAM-001.7-A4-checkerboard-19mm.pdf'
    make_board(board)
    reference = ROOT/'reference'
    reference.mkdir(exist_ok=True)
    archive = Path('/mnt/f/USB camera/AI视觉USB摄像头/8.程序源码/yahboomcar_ws.zip')
    with zipfile.ZipFile(archive) as zipped:
        raw = zipped.read('yahboomcar_ws/src/yahboomcar_visual/AR/USB_camera.yaml')
    destination = reference/'USB_camera.yaml'
    if not destination.exists():
        with destination.open('xb') as stream:
            stream.write(raw)
    assert destination.read_bytes() == raw
    print('Vendor SHA-256:', hashlib.sha256(raw).hexdigest(), flush=True)
    session = ROOT/'synthetic-check'
    fixture(session)
    output = ROOT/'synthetic-results'
    subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('fit.py')),
                    str(session), str(output), '--synthetic'], check=True)


if __name__ == '__main__':
    main()
