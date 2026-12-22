import sys, trimesh, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
paths = sys.argv[1:-1]; out = sys.argv[-1]
meshes = [trimesh.load(p, force="mesh") for p in paths]
views = [(20, -60), (0, 0), (0, -90), (90, -90)]
fig = plt.figure(figsize=(16, 4.5))
allv = np.vstack([m.vertices for m in meshes]); c = allv.mean(0); r = (allv.max(0)-allv.min(0)).max()/2
cols = ["#8aa", "#c96", "#69c", "#9c6", "#c69", "#bb5", "#777"]
for i, (el, az) in enumerate(views):
    ax = fig.add_subplot(1, 4, i+1, projection="3d")
    for j, m in enumerate(meshes):
        f = m.faces if len(m.faces) < 60000 else m.faces[np.random.default_rng(0).choice(len(m.faces), 60000, replace=False)]
        pc = Poly3DCollection(m.vertices[f], facecolor=cols[j % len(cols)], edgecolor="none", alpha=1.0)
        n = m.face_normals[np.searchsorted(np.arange(len(m.faces)), 0)] if False else None
        ax.add_collection3d(pc)
    for k, s in enumerate("xyz"):
        getattr(ax, f"set_{s}lim")(c[k]-r, c[k]+r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
    ax.set_title(f"el={el} az={az}")
plt.tight_layout(); plt.savefig(out, dpi=80)
