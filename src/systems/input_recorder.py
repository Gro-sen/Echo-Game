from collections import deque


class InputRecorder:
    def __init__(self, max_frames: int):
        self.frames = deque(maxlen=max_frames)

    def push(self, frame):
        self.frames.append(frame)

    def snapshot(self):
        return list(self.frames)

    def clear(self):
        self.frames.clear()