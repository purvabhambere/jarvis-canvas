import numpy as np
import cv2
import math


def rotation_matrix(rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
    Ry = np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    Rz = np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])
    return Rz @ Ry @ Rx


def project_points(vertices, pos, rot_deg, scale, W, H, fov=60):
    rx = math.radians(rot_deg[0])
    ry = math.radians(rot_deg[1])
    rz = math.radians(rot_deg[2])
    R  = rotation_matrix(rx, ry, rz)
    f  = (W / 2) / math.tan(math.radians(fov / 2))
    pts2d = []
    for v in vertices:
        p = R @ (np.array(v) * scale) + np.array(pos)
        z = max(p[2], 0.1)
        sx = int(p[0] * f / z + W / 2)
        sy = int(-p[1] * f / z + H / 2)
        pts2d.append((sx, sy, z))
    return pts2d


class Object3D:
    def __init__(self, name="object"):
        self.name     = name
        self.pos      = [0.0, 0.0, 6.0]   # z=6 keeps objects normal sized
        self.rot      = [20.0, 30.0, 0.0]
        self.scale    = 1.0
        self.color    = (200, 180, 255)
        self.selected = False
        self.vertices = []
        self.edges    = []
        self.faces    = []

    def translate(self, dx, dy):
        self.pos[0] += dx
        self.pos[1] += dy

    def rotate(self, drx, dry):
        self.rot[0] += drx
        self.rot[1] += dry

    def scale_by(self, f):
        self.scale = max(0.2, min(self.scale * f, 6.0))

    def draw(self, frame):
        if not self.vertices:
            return
        W, H = frame.shape[1], frame.shape[0]
        pts  = project_points(self.vertices, self.pos,
                               self.rot, self.scale, W, H)

        # Draw filled faces (back to front)
        face_depths = []
        for fi, face in enumerate(self.faces):
            avg_z = sum(pts[i][2] for i in face) / len(face)
            face_depths.append((avg_z, fi))
        face_depths.sort(reverse=True)

        for avg_z, fi in face_depths:
            face = self.faces[fi]
            poly = np.array([(pts[i][0], pts[i][1]) for i in face], np.int32)
            shade = max(0.35, min(1.0, 5.0 / avg_z))
            r = int(self.color[0] * shade)
            g = int(self.color[1] * shade)
            b = int(self.color[2] * shade)
            if self.selected:
                r = min(255, r + 50)
                g = min(255, g + 50)
            cv2.fillPoly(frame, [poly], (b, g, r))

        # Edges
        edge_col = (255, 255, 255) if self.selected else (160, 160, 160)
        for e in self.edges:
            p1 = (pts[e[0]][0], pts[e[0]][1])
            p2 = (pts[e[1]][0], pts[e[1]][1])
            cv2.line(frame, p1, p2, edge_col, 1, cv2.LINE_AA)

        # Label above object
        cx = int(sum(p[0] for p in pts) / max(len(pts), 1))
        cy = int(min(p[1] for p in pts)) - 12
        lc = (0, 255, 255) if self.selected else (200, 200, 200)
        cv2.putText(frame, self.name, (cx - 20, max(cy, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, lc, 1, cv2.LINE_AA)

    def screen_center(self, W, H):
        if not self.vertices:
            return W // 2, H // 2
        pts = project_points(self.vertices, self.pos,
                              self.rot, self.scale, W, H)
        cx = int(sum(p[0] for p in pts) / len(pts))
        cy = int(sum(p[1] for p in pts) / len(pts))
        return cx, cy


# ── Shapes ─────────────────────────────────────────────────────────────

class Cube(Object3D):
    def __init__(self):
        super().__init__("Cube")
        self.color = (140, 180, 255)
        s = 1.0
        self.vertices = [
            [-s,-s,-s],[s,-s,-s],[s,s,-s],[-s,s,-s],
            [-s,-s, s],[s,-s, s],[s,s, s],[-s,s, s],
        ]
        self.edges = [
            (0,1),(1,2),(2,3),(3,0),
            (4,5),(5,6),(6,7),(7,4),
            (0,4),(1,5),(2,6),(3,7),
        ]
        self.faces = [
            [0,1,2,3],[4,5,6,7],
            [0,4,7,3],[1,5,6,2],
            [0,1,5,4],[3,2,6,7],
        ]


class Sphere(Object3D):
    def __init__(self):
        super().__init__("Sphere")
        self.color  = (180, 140, 255)
        # LOW poly — 8 slices x 6 stacks = fast & readable
        slices, stacks = 8, 6
        self.vertices = []
        self.edges    = []
        self.faces    = []
        for j in range(stacks + 1):
            lat = math.pi * (-0.5 + j / stacks)
            for i in range(slices):
                lon = 2 * math.pi * i / slices
                x = math.cos(lat) * math.cos(lon)
                y = math.sin(lat)
                z = math.cos(lat) * math.sin(lon)
                self.vertices.append([x, y, z])
        for j in range(stacks):
            for i in range(slices):
                a = j * slices + i
                b = j * slices + (i + 1) % slices
                c = (j + 1) * slices + (i + 1) % slices
                d = (j + 1) * slices + i
                self.faces.append([a, b, c, d])
                self.edges.append((a, b))
                self.edges.append((a, d))


class Pyramid(Object3D):
    def __init__(self):
        super().__init__("Pyramid")
        self.color = (140, 255, 180)
        self.vertices = [
            [ 0.0, 1.5, 0.0],
            [-1.0,-1.0, 1.0],[1.0,-1.0, 1.0],
            [ 1.0,-1.0,-1.0],[-1.0,-1.0,-1.0],
        ]
        self.edges = [
            (0,1),(0,2),(0,3),(0,4),
            (1,2),(2,3),(3,4),(4,1),
        ]
        self.faces = [
            [0,1,2],[0,2,3],[0,3,4],[0,4,1],
            [1,4,3,2],
        ]


class CircuitBoard(Object3D):
    def __init__(self):
        super().__init__("Circuit board")
        self.color = (60, 180, 80)
        w, h, d    = 2.0, 0.15, 1.5
        self.vertices = [
            [-w,-h,-d],[w,-h,-d],[w,h,-d],[-w,h,-d],
            [-w,-h, d],[w,-h, d],[w,h, d],[-w,h, d],
            [-1.2,h,-0.8],[-0.7,h+0.3,-0.8],
            [-0.7,h+0.3,-0.4],[-1.2,h+0.3,-0.4],
            [0.2,h,0.1],[0.7,h,0.1],
            [0.7,h+0.4,0.1],[0.2,h+0.4,0.1],
        ]
        self.edges = [
            (0,1),(1,2),(2,3),(3,0),
            (4,5),(5,6),(6,7),(7,4),
            (0,4),(1,5),(2,6),(3,7),
            (8,9),(9,10),(10,11),(11,8),
            (12,13),(13,14),(14,15),(15,12),
        ]
        self.faces = [
            [0,1,2,3],[4,5,6,7],
            [0,4,7,3],[1,5,6,2],
            [0,1,5,4],[3,2,6,7],
            [8,9,10,11],
            [12,13,14,15],
        ]


class SkeletonModel(Object3D):
    def __init__(self):
        super().__init__("Skeleton")
        self.color    = (220, 215, 200)
        self.vertices = [
            [0,0,0],[0,0.6,0],[0,1.2,0],[0,1.8,0],[0,2.4,0],
            [-0.7,2.4,0],[0.7,2.4,0],
            [0,2.85,0],
            [-1.1,1.8,0],[-1.4,1.0,0],
            [1.1,1.8,0],[1.4,1.0,0],
            [-0.45,0,0],[0.45,0,0],
            [-0.5,-1.2,0],[-0.45,-2.5,0],
            [0.5,-1.2,0],[0.45,-2.5,0],
        ]
        self.edges = [
            (0,1),(1,2),(2,3),(3,4),
            (5,6),(4,7),
            (5,8),(8,9),
            (6,10),(10,11),
            (0,12),(0,13),
            (12,14),(14,15),
            (13,16),(16,17),
        ]
        self.faces = []   # skeleton is edges only


class OBJObject(Object3D):
    def __init__(self, filepath):
        name = filepath.split("/")[-1].replace(".obj", "")
        super().__init__(name)
        self.color = (200, 170, 255)
        self._load(filepath)

    def _load(self, path):
        raw_v, raw_f = [], []
        try:
            with open(path) as f:
                for line in f:
                    tok = line.split()
                    if not tok:
                        continue
                    if tok[0] == "v":
                        raw_v.append([float(x) for x in tok[1:4]])
                    elif tok[0] == "f":
                        idxs = [int(p.split("/")[0]) - 1 for p in tok[1:]]
                        raw_f.append(idxs)
        except Exception as e:
            print(f"OBJ load error: {e}")
            return
        if not raw_v:
            return
        arr    = np.array(raw_v)
        center = arr.mean(axis=0)
        span   = (arr.max(axis=0) - arr.min(axis=0)).max()
        scale  = 2.0 / max(span, 1e-6)
        self.vertices = ((arr - center) * scale).tolist()
        edge_set = set()
        for face in raw_f:
            self.faces.append(face)
            for i in range(len(face)):
                e = tuple(sorted((face[i], face[(i+1) % len(face)])))
                edge_set.add(e)
        self.edges = list(edge_set)