"""A server that does not hold the hands shows nothing on the person's screen: its sweep sends 'idle' to its overlay
whether or not it remembers its glow being on (a frame can outlive its glow and stay up as long as its window lives).
A server that holds the hands is never blanked by the sweep. Pure stand-ins: no overlay starts, no window is touched.
NH1: not the holder, glow remembered off, overlay alive -> idle sent.
NH2: not the holder, glow remembered on -> idle sent and the glow forgotten.
NH3: the holder -> nothing sent.
NH4: overlay not running -> nothing started, nothing sent."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import mcp_server as m  # noqa: E402


class FakeOv:
    def __init__(self, alive=True):
        self.alive = alive
        self.idles = 0

    def idle(self):
        self.idles += 1


class FakeHands:
    def __init__(self, alive=True):
        self.use_overlay = True
        self.ov = FakeOv(alive)


class FakeBouncer:
    def __init__(self, me: bool):
        self.me = me

    def status(self):
        return {"holder": "me" if self.me else "someone-else"}

    def _is_me(self, holder):
        return holder == "me"


def run(holder_is_me: bool, glow: bool, alive: bool = True):
    h = FakeHands(alive)
    saved = (m._state.get("hands"), m._state.get("glow"), m._bouncer)
    try:
        m._state["hands"] = h
        if glow:
            m._state["glow"] = True
        else:
            m._state.pop("glow", None)
        m._bouncer = lambda: FakeBouncer(holder_is_me)
        m._clear_if_not_holder()
        m.POOL.submit(lambda: None).result(timeout=5)  # the one-worker pool has run the job
        return h.ov.idles, m._state.get("glow")
    finally:
        m._state["hands"], m._bouncer = saved[0], saved[2]
        if saved[1] is None:
            m._state.pop("glow", None)
        else:
            m._state["glow"] = saved[1]


res = {}
idles, glow = run(holder_is_me=False, glow=False)
res["NH1"] = idles == 1
idles, glow = run(holder_is_me=False, glow=True)
res["NH2"] = idles == 1 and not glow
idles, glow = run(holder_is_me=True, glow=True)
res["NH3"] = idles == 0 and glow is True
idles, glow = run(holder_is_me=False, glow=False, alive=False)
res["NH4"] = idles == 0
for k, v in res.items():
    print(f"{k}: {'PASS' if v else 'FAIL'}")
print("SUMMARY " + " ".join(f"{k}:{'PASS' if v else 'FAIL'}" for k, v in res.items()))
sys.exit(0 if all(res.values()) else 1)
