import cv2
import numpy as np
from datetime import datetime
import os


class CanvasOverlay:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.canvas = np.zeros((h, w, 4), dtype=np.uint8)
        self._prev = None
        self.color = (0, 140, 255, 255)
        self.size = 6
        self.eraser = 45

    def draw(self, pt):
        if self._prev and pt:
            cv2.line(self.canvas, self._prev, pt, self.color, self.size, cv2.LINE_AA)
        self._prev = pt

    def erase(self, pt):
        if pt:
            cv2.circle(self.canvas, pt, self.eraser, (0,0,0,0), -1)
        self._prev = None

    def reset_stroke(self):
        self._prev = None

    def clear(self):
        self.canvas[:] = 0
        self._prev = None

    def blend(self, frame):
        bgr   = self.canvas[:, :, :3]
        alpha = self.canvas[:, :, 3:4].astype(np.float32) / 255.0
        out   = frame.astype(np.float32) * (1 - alpha) + bgr.astype(np.float32) * alpha
        return out.astype(np.uint8)

    def save(self, directory="output"):
        os.makedirs(directory, exist_ok=True)
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(directory, f"jarvis_{ts}.png")
        white = np.ones((self.h, self.w, 3), dtype=np.uint8) * 255
        cv2.imwrite(path, self.blend(white))
        return path

    def set_color(self, bgr):
        self.color = (*bgr, 255)

    def set_size(self, s):
        self.size = max(2, min(s, 50))