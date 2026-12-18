"""Render a vector A4 target at exact physical dimensions."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle

from target import SQUARE_M


def make_board(path):
    fig = plt.figure(figsize=(297/25.4, 210/25.4))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 297), ylim=(0, 210))
    ax.set_axis_off()
    square_mm = SQUARE_M * 1000
    left, bottom = (297 - 10*square_mm)/2, 44
    for row in range(7):
        for col in range(10):
            if (row + col) % 2 == 0:
                ax.add_patch(Rectangle((left+square_mm*col, bottom+square_mm*row),
                                       square_mm, square_mm,
                                       facecolor='black', linewidth=0))
    ax.text(148.5, 197, f'CAM-001.7 | 9 x 6 inner corners | {square_mm:g} mm squares',
            ha='center', fontsize=12)
    ax.text(148.5, 34, 'A4 landscape | Print at 100% / Actual size | Disable Fit to page',
            ha='center', fontsize=11)
    ax.plot([98.5, 198.5], [22, 22], color='black', linewidth=.65)
    for x in (98.5, 198.5):
        ax.plot([x, x], [19, 25], color='black', linewidth=.65)
    ax.plot([260, 260], [64, 164], color='black', linewidth=.65)
    for y in (64, 164):
        ax.plot([257, 263], [y, y], color='black', linewidth=.65)
    ax.text(148.5, 14, '100 mm between tick centers', ha='center', fontsize=9)
    ax.text(269, 114, '100 mm', va='center', rotation=90, fontsize=9)
    fig.savefig(path, format='pdf', metadata={'Title': f'CAM-001.7 {square_mm:g} mm chessboard'})
    plt.close(fig)


if __name__ == '__main__':
    make_board(Path(sys.argv[1]))
