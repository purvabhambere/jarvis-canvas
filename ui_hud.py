import cv2
import numpy as np

SHAPES  = ["Cube", "Sphere", "Pyramid", "Circuit board", "Skeleton"]
BTN_W   = 130
BTN_H   = 42
BTN_PAD = 8
BTN_Y   = 10

COLOR_PALETTE = {
    "Orange": (0,   140, 255),
    "Cyan":   (220, 200,   0),
    "Green":  (0,   200,  80),
    "White":  (240, 240, 240),
    "Red":    (0,     0, 220),
    "Purple": (180,   0, 180),
}
SW_W, SW_H   = 52, 30
SW_Y         = BTN_Y + BTN_H + 10

HOVER_NEEDED    = 25
COOLDOWN_FRAMES = 60


class UIHud:
    def __init__(self, W, H):
        self.W = W
        self.H = H
        self._notif       = ""
        self._notif_timer = 0
        self._shape_rects = {}
        self._color_rects = {}
        self._load_rect   = None
        self._hover       = {}
        self._cooldown    = {}
        self._build_rects()

    def _build_rects(self):
        x = BTN_PAD
        for name in SHAPES:
            self._shape_rects[name] = (x, BTN_Y, x + BTN_W, BTN_Y + BTN_H)
            self._hover[name]    = 0
            self._cooldown[name] = 0
            x += BTN_W + BTN_PAD
        self._load_rect              = (x, BTN_Y, x + BTN_W, BTN_Y + BTN_H)
        self._hover["load_obj"]      = 0
        self._cooldown["load_obj"]   = 0

        x = BTN_PAD
        for name in COLOR_PALETTE:
            self._color_rects[name] = (x, SW_Y, x + SW_W, SW_Y + SW_H)
            x += SW_W + 6

    def toolbar_bottom(self):
        return SW_Y + SW_H + 8

    def notify(self, text, frames=80):
        self._notif       = text
        self._notif_timer = frames

    def reset_hover(self):
        """Reset all hover counters — call after scene reset."""
        for k in self._hover:
            self._hover[k]    = 0
            self._cooldown[k] = 0

    # ------------------------------------------------------------------ #
    # Hover update
    # ------------------------------------------------------------------ #
    def update_hover(self, pt):
        triggered = None

        for k in self._cooldown:
            if self._cooldown[k] > 0:
                self._cooldown[k] -= 1

        if pt is not None:
            px, py = pt

            for name, (x1, y1, x2, y2) in self._shape_rects.items():
                if self._cooldown[name] > 0:
                    self._hover[name] = 0
                    continue
                if x1 <= px <= x2 and y1 <= py <= y2:
                    self._hover[name] += 1
                    if self._hover[name] >= HOVER_NEEDED:
                        triggered            = ("spawn", name)
                        self._hover[name]    = 0
                        self._cooldown[name] = COOLDOWN_FRAMES
                else:
                    self._hover[name] = max(0, self._hover[name] - 2)

            x1, y1, x2, y2 = self._load_rect
            if self._cooldown["load_obj"] > 0:
                self._hover["load_obj"] = 0
            elif x1 <= px <= x2 and y1 <= py <= y2:
                self._hover["load_obj"] += 1
                if self._hover["load_obj"] >= HOVER_NEEDED:
                    triggered                  = ("load_obj", None)
                    self._hover["load_obj"]    = 0
                    self._cooldown["load_obj"] = COOLDOWN_FRAMES
            else:
                self._hover["load_obj"] = max(0, self._hover["load_obj"] - 2)
        else:
            for k in self._hover:
                self._hover[k] = max(0, self._hover[k] - 1)

        return triggered

    def check_color_pick(self, pt):
        if pt is None:
            return None
        px, py = pt
        vals = list(COLOR_PALETTE.values())
        for i, (name, (x1, y1, x2, y2)) in enumerate(self._color_rects.items()):
            if x1 <= px <= x2 and y1 <= py <= y2:
                return vals[i]
        return None

    # ------------------------------------------------------------------ #
    # Start screen overlay — shown when scene is empty
    # ------------------------------------------------------------------ #
    def draw_start_screen(self, frame):
        # Clean — just a subtle hint text, no overlay, no cards
        hint = "Point index finger at a shape above and HOLD to spawn"
        hw   = cv2.getTextSize(hint, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)[0][0]
        cv2.putText(frame, hint,
                    (self.W//2 - hw//2, self.H - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (160, 180, 200), 1, cv2.LINE_AA)

    # ------------------------------------------------------------------ #
    # Main draw — toolbar + HUD
    # ------------------------------------------------------------------ #
    def draw(self, frame, active_shape, active_color_bgr,
             mode, obj_name, fps, hover_pt=None, scene_empty=False):

        # Show start screen when no objects in scene
        if scene_empty:
            self.draw_start_screen(frame)

        overlay = frame.copy()

        # Toolbar background
        cv2.rectangle(overlay, (0, 0),
                      (self.W, self.toolbar_bottom()), (12, 12, 25), -1)

        # Shape buttons
        for name, (x1, y1, x2, y2) in self._shape_rects.items():
            is_active   = (name == active_shape) and not scene_empty
            progress    = self._hover.get(name, 0) / HOVER_NEEDED
            is_hovered  = (hover_pt is not None and
                           x1 <= hover_pt[0] <= x2 and
                           y1 <= hover_pt[1] <= y2)
            on_cooldown = self._cooldown.get(name, 0) > 0

            bg  = (60,140,230) if is_active else (40,80,140) if is_hovered else (25,25,55)
            cv2.rectangle(overlay, (x1,y1), (x2,y2), bg, -1)

            if progress > 0 and not on_cooldown:
                fw = int((x2-x1) * progress)
                cv2.rectangle(overlay, (x1, y2-5), (x1+fw, y2),
                              (80,220,255), -1)

            bdr = (120,210,255) if is_active else (60,60,110)
            cv2.rectangle(overlay, (x1,y1), (x2,y2), bdr, 1)
            tc = (255,255,255) if is_active else (180,190,220)
            cv2.putText(overlay, name, (x1+8, y1+26),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, tc, 1, cv2.LINE_AA)

            if is_hovered and 0 < progress < 1.0:
                cv2.putText(overlay, f"{int(progress*100)}%",
                            (x1+8, y2-7),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.32,
                            (80,220,255), 1, cv2.LINE_AA)

        # Load OBJ button
        x1,y1,x2,y2 = self._load_rect
        prog_load    = self._hover.get("load_obj", 0) / HOVER_NEEDED
        is_hov_load  = (hover_pt is not None and
                        x1<=hover_pt[0]<=x2 and y1<=hover_pt[1]<=y2)
        cv2.rectangle(overlay,(x1,y1),(x2,y2),
                      (30,80,30) if is_hov_load else (20,50,20),-1)
        if prog_load > 0:
            fw = int((x2-x1)*prog_load)
            cv2.rectangle(overlay,(x1,y2-5),(x1+fw,y2),(80,255,120),-1)
        cv2.rectangle(overlay,(x1,y1),(x2,y2),(60,180,80),1)
        cv2.putText(overlay,"Load .obj",(x1+6,y1+26),
                    cv2.FONT_HERSHEY_SIMPLEX,0.48,(120,255,140),1,cv2.LINE_AA)

        # ── Color palette row (always visible) ─────────────────────────
        vals = list(COLOR_PALETTE.values())
        for i,(name,(x1,y1,x2,y2)) in enumerate(self._color_rects.items()):
            col = vals[i]
            cv2.rectangle(overlay,(x1,y1),(x2,y2),col,-1)
            # Selected indicator
            if list(col) == list(active_color_bgr):
                cv2.rectangle(overlay,(x1-2,y1-2),(x2+2,y2+2),(255,255,255),2)
            # Hover highlight
            if (hover_pt is not None and
                    x1<=hover_pt[0]<=x2 and y1<=hover_pt[1]<=y2):
                cv2.rectangle(overlay,(x1,y1),(x2,y2),(255,255,255),2)
            # Color name label
            cv2.putText(overlay, name[:3],
                        (x1+4, y2-6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.3,
                        (20,20,20), 1, cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.88, frame, 0.12, 0, frame)

        # Gesture hint top-right (only when scene has objects)
        if not scene_empty:
            hints = {
                "DRAW":        "Draw  index up",
                "ERASE":       "Erase  2 fingers",
                "GRAB":        "Move  fist",
                "PINCH_SCALE": "Scale  pinch",
                "SELECT":      "Select  3+ fingers",
                "CLEAR":       "Reset  pinky",
                "IDLE":        "No gesture",
            }
            hint = hints.get(mode, mode)
            cv2.putText(frame, hint,
                        (self.W - 310, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.58,
                        (100,230,255), 1, cv2.LINE_AA)

            # Bottom HUD bar
            hud_y = self.H - 38
            cv2.rectangle(frame,(0,hud_y-6),(580,self.H),(8,8,18),-1)
            txt = (f"Mode: {mode}   "
                   f"Object: {obj_name or 'none'}   "
                   f"FPS: {fps:.0f}")
            cv2.putText(frame, txt, (10, hud_y+18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                        (100,230,255), 1, cv2.LINE_AA)

        # Notification (always show)
        if self._notif_timer > 0:
            nt = self._notif
            tw = cv2.getTextSize(nt, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)[0][0]
            nx = self.W//2 - tw//2
            ny = self.H//2 + 30
            cv2.rectangle(frame,(nx-14,ny-30),(nx+tw+14,ny+12),(10,10,30),-1)
            cv2.putText(frame, nt,(nx,ny),
                        cv2.FONT_HERSHEY_SIMPLEX,0.75,
                        (80,240,255),2,cv2.LINE_AA)
            self._notif_timer -= 1