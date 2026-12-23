"""Decision 0057: TRICERATOPS slots are exclusive across deep processes; a run waits for a free slot."""
import threading, time
from vic import deep
from vic.ops import platform

def test_one_slot_serialises(monkeypatch, tmp_path):
    monkeypatch.setattr(deep, "STATE", tmp_path); monkeypatch.setitem(platform.OPS, "deep", dict(tri_slots=1, tri_need_gb=0))
    monkeypatch.setattr(deep, "SLOT_POLL", 0.01)
    inside, peak = [0], [0]; lock = threading.Lock()
    def job():
        with deep.tri_slot():
            with lock: inside[0] += 1; peak[0] = max(peak[0], inside[0])
            time.sleep(0.05)
            with lock: inside[0] -= 1
    ts = [threading.Thread(target=job) for _ in range(4)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert peak[0] == 1

def test_two_slots_allow_two(monkeypatch, tmp_path):
    monkeypatch.setattr(deep, "STATE", tmp_path); monkeypatch.setitem(platform.OPS, "deep", dict(tri_slots=2, tri_need_gb=0))
    monkeypatch.setattr(deep, "SLOT_POLL", 0.01)
    inside, peak = [0], [0]; lock = threading.Lock()
    def job():
        with deep.tri_slot():
            with lock: inside[0] += 1; peak[0] = max(peak[0], inside[0])
            time.sleep(0.1)
            with lock: inside[0] -= 1
    ts = [threading.Thread(target=job) for _ in range(4)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert peak[0] == 2
