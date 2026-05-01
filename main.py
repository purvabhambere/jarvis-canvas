"""
JARVIS 3D Air Canvas
====================
Gestures:
  ☝  Index only          → Draw
  ✌  Index + middle      → Erase
  ✊  Fist                → Move selected object
  🤏  Thumb+index pinch   → Scale object
  3+ fingers             → Select nearest object
  🤙  Pinky only          → RESET everything (start screen)
  S  key                 → Save screenshot
  D  key                 → Delete selected object
  Q / ESC                → Quit
"""

import cv2
import time
import os
import threading

from hand_detector  import HandDetector
from gesture_engine import GestureEngine, GestureMode
from scene_manager  import SceneManager
from canvas_overlay import CanvasOverlay
from ui_hud         import UIHud
from utils          import draw_cursor

_obj_path_result  = [None]
_obj_input_active = [False]


def _ask_obj_path():
    print("\n" + "="*50)
    print("TYPE the full path to your .obj file:")
    print("Example: /Users/purvabhambere/Desktop/teapot.obj")
    print("="*50)
    path = input("Path: ").strip()
    _obj_path_result[0] = path if (path and os.path.exists(path)) else ""
    _obj_input_active[0] = False


def request_obj_file():
    if not _obj_input_active[0]:
        _obj_path_result[0]  = None
        _obj_input_active[0] = True
        threading.Thread(target=_ask_obj_path, daemon=True).start()


def poll_obj_result():
    if _obj_input_active[0]:
        return None
    return _obj_path_result[0]


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Cannot open webcam.")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    detector        = HandDetector()
    engine          = GestureEngine()
    scene           = SceneManager()
    canvas          = CanvasOverlay(W, H)
    hud             = UIHud(W, H)

    active_shape    = "Cube"
    draw_color      = (0, 140, 255)
    prev_palm       = None
    prev_time       = time.time()
    waiting_for_obj = False

    print("="*50)
    print("JARVIS 3D Air Canvas ready!")
    print("Point index finger at toolbar and HOLD to spawn.")
    print("Pinky gesture = full reset back to start screen.")
    print("="*50)

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame, 1)

        scene_empty = len(scene.objects) == 0

        # ── OBJ loading via background thread ───────────────────────────
        if waiting_for_obj:
            result = poll_obj_result()
            if result is None:
                cv2.putText(frame,
                    "Go to terminal — type .obj path and press Enter",
                    (W//2 - 330, H//2 - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                    (80,255,200), 2, cv2.LINE_AA)
            elif result == "":
                hud.notify("File not found!")
                waiting_for_obj     = False
                _obj_path_result[0] = None
            else:
                scene.load_obj(result)
                hud.notify(f"Loaded: {result.split('/')[-1]}")
                waiting_for_obj     = False
                _obj_path_result[0] = None

        # ── Hand detection ───────────────────────────────────────────────
        frame         = detector.process(frame)
        finger_states = detector.get_finger_states()
        pinch_dist    = detector.pinch_distance(4, 8)
        mode          = engine.update(finger_states, pinch_dist,
                                      detector.raw_landmarks)
        index_tip     = detector.get_landmark(8)
        palm_pos      = detector.palm_center()
        toolbar_btm   = hud.toolbar_bottom()

        # ── Toolbar hover ────────────────────────────────────────────────
        in_toolbar = (index_tip is not None and
                      index_tip[1] < toolbar_btm)
        triggered  = hud.update_hover(index_tip if in_toolbar else None)

        if triggered:
            kind, val = triggered
            if kind == "spawn":
                active_shape = val
                scene.add_object(val)
                hud.notify(f"{val} added!")
            elif kind == "load_obj":
                request_obj_file()
                waiting_for_obj = True
                hud.notify("Check terminal!")

        # ── Gesture dispatch ─────────────────────────────────────────────
        if mode == GestureMode.DRAW:
            # Color pick from palette
            picked = hud.check_color_pick(index_tip)
            if picked:
                draw_color = picked
                canvas.set_color(picked)
                hud.notify("Color changed!")
            elif index_tip and index_tip[1] > toolbar_btm:
                canvas.draw(index_tip)
            else:
                canvas.reset_stroke()

        elif mode == GestureMode.ERASE:
            it  = detector.get_landmark(8)
            mt  = detector.get_landmark(12)
            mid = None
            if it and mt:
                mid = ((it[0]+mt[0])//2, (it[1]+mt[1])//2)
            canvas.erase(mid)

        elif mode == GestureMode.GRAB:
            if palm_pos and prev_palm and not scene_empty:
                dx = palm_pos[0] - prev_palm[0]
                dy = palm_pos[1] - prev_palm[1]
                scene.move_selected(dx, dy)
            canvas.reset_stroke()

        elif mode == GestureMode.PINCH_SCALE:
            delta = engine.scale_delta()
            scene.scale_selected(delta)
            canvas.reset_stroke()

        elif mode == GestureMode.SELECT:
            if index_tip and index_tip[1] > toolbar_btm and not scene_empty:
                scene.select_nearest(index_tip[0], index_tip[1], W, H)
                if scene.selected:
                    hud.notify(f"Selected: {scene.selected.name}")
            canvas.reset_stroke()

        elif mode == GestureMode.CLEAR:
            if engine.mode_changed():
                # Full reset — objects + canvas + hover counters
                scene.reset_scene()
                canvas.clear()
                hud.reset_hover()
                draw_color   = (0, 140, 255)
                canvas.set_color(draw_color)
                active_shape = "Cube"
                hud.notify("Scene reset!")

        else:
            canvas.reset_stroke()

        prev_palm = palm_pos if detector.hand_detected() else None

        # ── Render 3D objects ────────────────────────────────────────────
        if not scene_empty:
            scene.render_all(frame)

        # ── Blend canvas strokes ─────────────────────────────────────────
        frame = canvas.blend(frame)

        # ── HUD + start screen ───────────────────────────────────────────
        fps       = 1.0 / max(time.time() - prev_time, 1e-6)
        prev_time = time.time()
        obj_name  = scene.selected.name if scene.selected else None

        hud.draw(frame, active_shape, draw_color,
                 mode.name, obj_name, fps,
                 hover_pt=index_tip,
                 scene_empty=scene_empty)

        if not scene_empty:
            draw_cursor(frame, index_tip, draw_color, canvas.size, mode.name)

        cv2.imshow(
            "JARVIS 3D Air Canvas  [Q/ESC=quit | S=save | D=delete]",
            frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), 27):
            break
        elif key == ord('s'):
            path = canvas.save("output")
            hud.notify("Saved!")
            print(f"Saved: {path}")
        elif key == ord('d'):
            if not scene_empty:
                scene.remove_selected()
                hud.notify("Object deleted!")
        elif key in (ord('+'), ord('=')):
            canvas.set_size(canvas.size + 2)
        elif key == ord('-'):
            canvas.set_size(canvas.size - 2)

    cap.release()
    cv2.destroyAllWindows()
    print("Bye!")


if __name__ == "__main__":
    main()