"""Seam test for kitchen runs: straight runs of one module or mixed modules,
facing south (side by side) and facing east (stacked), free and against a wall.

    python3.13 Source/Art3D/seamcheck_kitchen.py

Same-kind runs should score low; a tall unit beside a counter or a hutch is a
real step (different heights), not a misaligned seam."""
from PIL import Image

K = "Textures/Things/Building/Furniture/Slopkea/Kitchen/Slopkea_"


def px(n):
    return Image.open(K + n + ".png").convert("RGBA").load()


def seam(a, b, side):
    tot = 0
    for t in range(8, 184):
        pa, pb = (a[191, t], b[0, t]) if side == "east" else (a[t, 0], b[t, 191])
        tot += abs(sum(pa[:3]) - sum(pb[:3])) / 3 + abs(pa[3] - pb[3]) * 0.5
    return tot / 176


if __name__ == "__main__":
    runs = (("Cabinet",) * 3, ("Cabinet", "Sink", "Hob"), ("Oven",) * 3, ("Fridge",) * 3,
            ("Hutch",) * 3, ("Fridge", "Oven", "Hutch"))
    for back in ("", "b"):
        for run in runs:
            name = lambda f, k, m: f"{m}_{f}_{'j' if k > 0 else 'o'}{'j' if k < 2 else 'o'}{back}"
            s1 = [seam(px(name("south", k, run[k])), px(name("south", k + 1, run[k + 1])), "east") for k in range(2)]
            s2 = [seam(px(name("east", k, run[k])), px(name("east", k + 1, run[k + 1])), "north") for k in range(2)]
            print(f"{'-'.join(run):24s} back={back or '-'}  south-run {s1[0]:5.1f} {s1[1]:5.1f}   "
                  f"east-run {s2[0]:5.1f} {s2[1]:5.1f}")
