import mediapipe as mp
import cv2
import math


class HandDetector:
    TIP_IDS = [4, 8, 12, 16, 20]

    def __init__(self, max_hands=1, det_conf=0.75, track_conf=0.75):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=det_conf,
            min_tracking_confidence=track_conf,
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.spec = self.mp_draw.DrawingSpec(thickness=1, circle_radius=2)
        self.landmarks = []
        self.raw_landmarks = []

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.hands.process(rgb)
        rgb.flags.writeable = True
        h, w = frame.shape[:2]
        self.landmarks = []
        self.raw_landmarks = []
        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    frame, hand_lms,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.spec, self.spec,
                )
                for lm in hand_lms.landmark:
                    self.landmarks.append((int(lm.x * w), int(lm.y * h)))
                    self.raw_landmarks.append((lm.x, lm.y, lm.z))
        return frame

    def get_finger_states(self):
        if not self.landmarks:
            return [False] * 5
        states = [self.landmarks[4][0] < self.landmarks[3][0]]
        for tip in self.TIP_IDS[1:]:
            states.append(self.landmarks[tip][1] < self.landmarks[tip - 2][1])
        return states

    def get_landmark(self, idx):
        if self.landmarks and idx < len(self.landmarks):
            return self.landmarks[idx]
        return None

    def pinch_distance(self, a=4, b=8):
        if len(self.raw_landmarks) <= max(a, b):
            return 1.0
        la, lb = self.raw_landmarks[a], self.raw_landmarks[b]
        return math.sqrt((la[0]-lb[0])**2 + (la[1]-lb[1])**2 + (la[2]-lb[2])**2)

    def palm_center(self):
        idxs = [0, 5, 9, 13, 17]
        pts = [self.landmarks[i] for i in idxs if i < len(self.landmarks)]
        if not pts:
            return None
        return (sum(p[0] for p in pts) // len(pts),
                sum(p[1] for p in pts) // len(pts))

    def hand_detected(self):
        return bool(self.landmarks)