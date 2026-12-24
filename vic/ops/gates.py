"""Back-pressure for workers: memory-aware prefetch and network circuit breakers (opened and closed by the supervisor)."""
import threading, time
from . import store
from .platform import memory, ram_floor, disk_free, OPS

class Prefetch:
    """Limit on stars held in memory. RAM below the floor halves the limit (never below 2, so the hunt slows down but
    does not stall); it grows back one at a time once there is 1.5x the floor. Disk below the floor does block."""
    LOW = 2
    def __init__(self, limit, log=print, mem=lambda: memory()[0], floor=ram_floor, disk=disk_free):
        self.top = self.limit = limit; self.held = 0; self.cv = threading.Condition(); self.log = log
        self.mem, self.floor, self.disk, self.checked = mem, floor, disk, 0.0
    def adjust(self):
        m, f = self.mem(), self.floor()
        new = max(self.LOW, self.limit // 2) if m < f else (min(self.top, self.limit + 1) if m > 1.5 * f else self.limit)
        if new != self.limit:
            if new < self.limit: self.log(f"RAM {m / 2**30:.1f} GiB free, below {f / 2**30:.1f}: prefetch {self.limit} -> {new} stars")
            self.limit = new
    def acquire(self, stop):
        with self.cv:
            while not stop.is_set():
                if time.time() - self.checked > 5: self.checked = time.time(); self.adjust()
                if self.held < self.limit and self.disk() > OPS["floors"]["disk_gib"] * 2**30:
                    self.held += 1; return True
                self.cv.wait(2)
        return False
    def release(self):
        with self.cv: self.held = max(0, self.held - 1); self.cv.notify()

def breaker(c, name):
    return store.get(c, f"breaker:{name}", dict(state="closed", fails=0, until=0))

def wait_network(c, name, stop):
    """Block while the breaker is open. Waiting is not failure: the supervisor knows the breaker is open."""
    while not stop.is_set() and breaker(c, name)["state"] == "open": stop.wait(5)

def breaker_step(c, name, ok, t=None):
    """Advance one breaker after a probe. Opens after 3 failures in a row; re-probes at 60 s, 120 s ... 30 min. Returns
    (state, changed)."""
    t = t or time.time(); b = breaker(c, name); old = b["state"]
    if ok: b = dict(state="closed", fails=0, until=0)
    else:
        b["fails"] += 1
        if b["fails"] >= 3: b.update(state="open", until=t + min(1800, 60 * 2 ** (b["fails"] - 3)))
    store.put(c, f"breaker:{name}", b)
    return b["state"], b["state"] != old

def breaker_due(c, name, t=None):
    b = breaker(c, name); return b["state"] == "closed" or (t or time.time()) >= b["until"]
