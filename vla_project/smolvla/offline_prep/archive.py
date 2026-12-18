"""001.0 离线只读复核 Pages 两个原件，不搜索磁盘或改写原件。"""
from common import PROJECT, sha

SOURCE = "https://chatgpt.com/space/page_46e923629d1c8191acc5c1dec1cd5957"
FILES = {
    "M3S-SMOL-TRAIN-001.md": (20489, "9b4708f8cc71acef93c07fc6d0a378d547b075caaec45f6a744091d4a437331b"),
    "SmolVLA-Viewer.html": (36777, "2d7d0df49f28deabd356460d786da677c16c85012b7d96edaebe438f03b96af8"),
}


def verify():
    for name, check in FILES.items():
        path = PROJECT / "docs" / name
        if (path.stat().st_size, sha(path)) != check:
            raise ValueError(f"原件不符 {name}")
        print(name, *check)


if __name__ == "__main__":
    verify()
