from src.systems.input_recorder import InputRecorder


def test_recorder_keeps_max_frames():
    recorder = InputRecorder(max_frames=3)
    recorder.push((1, 0, False, 0, 0))
    recorder.push((0, 1, False, 0, 0))
    recorder.push((-1, 0, False, 0, 0))
    recorder.push((0, -1, False, 0, 0))

    snap = recorder.snapshot()
    assert len(snap) == 3
    assert snap[0] == (0, 1, False, 0, 0)