import cv2


def draw_cursor(frame, pt, color, size, mode_label):
    if pt is None:
        return
    if mode_label == "DRAW":
        cv2.circle(frame, pt, size + 5, (255,255,255), 1, cv2.LINE_AA)
        cv2.circle(frame, pt, size,     color,         2, cv2.LINE_AA)
    elif mode_label == "ERASE":
        cv2.circle(frame, pt, 40, (160,160,160), 2, cv2.LINE_AA)
        cv2.line(frame, (pt[0]-28,pt[1]), (pt[0]+28,pt[1]), (160,160,160), 1)
        cv2.line(frame, (pt[0],pt[1]-28), (pt[0],pt[1]+28), (160,160,160), 1)
    elif mode_label in ("GRAB",):
        cv2.circle(frame, pt, 22, (255, 200, 50), 2, cv2.LINE_AA)
    elif mode_label == "PINCH_SCALE":
        cv2.circle(frame, pt, 14, (50, 255, 150), 3, cv2.LINE_AA)
    elif mode_label == "SELECT":
        cv2.circle(frame, pt, 18, (100, 200, 255), 2, cv2.LINE_AA)