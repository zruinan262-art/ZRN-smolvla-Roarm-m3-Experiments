"""以最终配对统计绘制诊断图。未完成 36 对时不出正式结果。"""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fonts
import matplotlib.pyplot as plt


def load(name):
    return json.loads(Path(name + ".json").read_text())


def plot():
    camera = load("camera-summary")
    occlusion = load("live-summary")
    shifts = load("shift-summary")
    for view in camera.values():
        if view["n"] != 36:
            raise ValueError("incomplete camera controls")
    face = "/mnt/c/Windows/Fonts/msyh.ttc"
    fonts.fontManager.addfont(face)
    navy = "#142f41"
    muted = "#4e6879"
    green = "#007c70"
    blue = "#206ab3"
    plt.rcParams.update({
        "font.family": fonts.FontProperties(fname=face).get_name(),
        "axes.unicode_minus": False, "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#ccd3d9", "axes.labelcolor": muted, "text.color": navy,
        "xtick.color": muted, "ytick.color": muted,
    })
    fig = plt.figure(figsize=(14.5, 8.4), facecolor="#fbfcfe")
    fig.text(.05, .916, "单路相机能看到红球，能带动夹爪靠近它吗？", size=22, weight="bold")
    fig.text(.05, .86, "VLA–M3S–V1.4     /     36 条原示范 × 2 个阶段 × 5 个输入条件     /     单路实拍另做 3 组随机种子对照", size=11, color=muted)
    ax = fig.add_axes([.15, .235, .34, .50])
    ax.set_title("原示范回放    平均绝对动作误差，越低越好", loc="left", pad=20, size=13)
    order = ["both", "front", "swap-wrist", "swap-front", "other-front", "hold"]
    y = np.arange(len(order))[::-1]
    for phase, label, color, offset in [("early", "示范早期", blue, .16), ("near", "较近姿态", green, -.16)]:
        scores = [camera[phase]["results"][k]["mae"]["mean"] for k in order]
        ax.barh(y + offset, scores, height=.27, label=label, color=color)
        for j, val in enumerate(scores):
            ax.text(val + .007, y[j] + offset, f"{val:.3f}", va="center", fontsize=10)
    ax.set_yticks(y, ["原配双路", "仅前视", "双路，替换腕部", "双路，替换前视", "仅前视，替换前视", "保持当前状态"])
    ax.set_xlim(0, max(.52, ax.get_xlim()[1] + .055))
    ax.grid(axis="x", alpha=.2)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=False)
    ax.set_xlabel("源动作单位    •    每组 50 步 × 6 轴")
    ax = fig.add_axes([.635, .575, .30, .16])
    ax.set_title("遮挡后预测轨迹平均变化（mm）", loc="left", size=13, pad=20)
    for k, label, color, offset in [("ball", "红球区域", blue, .17), ("control", "邻近桌面", green, -.17)]:
        values = [occlusion[o]["summary"][k]["mean_delta_tcp_mm"]["mean"] for o in ["original", "cw90"]]
        ax.barh(np.array([1, 0]) + offset, values, height=.29, color=color, label=label)
        for j, val in enumerate(values):
            ax.text(val + 1.5, 1 - j + offset, f"{val:.1f}", va="center", fontsize=10)
    ax.set_yticks([1, 0], ["原朝向", "顺时针 90°"])
    ax.set_xlim(0, 125)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(.5, -.15))
    ax = fig.add_axes([.635, .215, .30, .165])
    ax.set_title("改变球位后，末点响应占目标位移的比例", loc="left", size=13, pad=19)
    for i, o in enumerate(["original", "cw90"]):
        # 同一批预测的两个投影假设，仅作数值敏感性展示。
        vals = np.array([[e["projected_gain"] for e in row["opposite_pairs"]] for row in shifts[o]]) * 100
        for j, color in enumerate([blue, green]):
            v = vals[:, j].mean()
            yy = 1-i + (.17 if j == 0 else -.17)
            ax.barh(yy, v, height=.29, color=color)
            ax.text(v + (.7 if v > 0 else -.7), yy, f"{v:+.1f}%", ha="left" if v > 0 else "right", va="center", fontsize=10)
    ax.axvline(0, lw=.9, color=navy)
    ax.set_xlim(-12, 34)
    ax.set_yticks([1, 0], ["原朝向", "顺时针 90°"])
    ax.set_xlabel("蓝色为原图横向，绿色为纵向。100% 表示同向等幅。")
    fig.text(.05, .06, "右侧使用实拍输入的离线干预与假设映射。左侧是原数据回放误差。所有数值均不能直接换算为实机成功率。", color=muted, size=11)
    fig.savefig("vision.png", dpi=155)
    fig.savefig("vision.pdf")
    fig.savefig("preview.png", dpi=60)


if __name__ == "__main__":
    plot()
