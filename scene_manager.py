import numpy as np
from object_3d import Cube, Sphere, Pyramid, CircuitBoard, SkeletonModel, OBJObject

BUILTIN = {
    "Cube":          Cube,
    "Sphere":        Sphere,
    "Pyramid":       Pyramid,
    "Circuit board": CircuitBoard,
    "Skeleton":      SkeletonModel,
}


class SceneManager:
    def __init__(self):
        self.objects  = []
        self.selected = None

    def add_object(self, name):
        if name not in BUILTIN:
            return None
        obj = BUILTIN[name]()
        n = len(self.objects)
        obj.pos = [(n % 3 - 1) * 2.5, 0.0, 6.0]
        self.objects.append(obj)
        self._select(obj)
        return obj

    def load_obj(self, path):
        obj = OBJObject(path)
        obj.pos = [0.0, 0.0, 6.0]
        self.objects.append(obj)
        self._select(obj)
        return obj

    def _select(self, obj):
        for o in self.objects:
            o.selected = False
        if obj:
            obj.selected = True
        self.selected = obj

    def deselect_all(self):
        for o in self.objects:
            o.selected = False
        self.selected = None

    def reset_scene(self):
        """Remove ALL objects and reset to clean start state."""
        self.objects.clear()
        self.selected = None

    def select_nearest(self, px, py, W, H):
        best, best_d = None, float("inf")
        for obj in self.objects:
            cx, cy = obj.screen_center(W, H)
            d = ((px-cx)**2 + (py-cy)**2) ** 0.5
            if d < best_d:
                best_d = d
                best   = obj
        if best and best_d < 150:
            self._select(best)
        return self.selected

    def remove_selected(self):
        if self.selected in self.objects:
            self.objects.remove(self.selected)
        self.deselect_all()

    def move_selected(self, dx, dy):
        if self.selected:
            self.selected.translate(dx * 0.005, -dy * 0.005)

    def rotate_selected(self, dx, dy):
        if self.selected:
            self.selected.rotate(dy * 0.5, dx * 0.5)

    def scale_selected(self, factor):
        if self.selected and 0.5 < factor < 2.0:
            self.selected.scale_by(factor)

    def render_all(self, frame):
        for obj in sorted(self.objects, key=lambda o: -o.pos[2]):
            if obj.vertices:
                obj.draw(frame)