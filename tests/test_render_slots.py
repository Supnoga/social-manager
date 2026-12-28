"""Poradie pri skladaní videí: krátke ide pred dlhým, skúška záberov nečaká na skladanie. Bez AI a bez prehliadača."""
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import explainer  # noqa: E402


def _wait(cond):
    end = time.time() + 5
    while not cond() and time.time() < end:
        time.sleep(.01)
    assert cond()


def test_short_goes_before_waiting_long(monkeypatch):
    slots = explainer._Slots()
    monkeypatch.setattr(explainer._Slots, "limit", staticmethod(lambda: 1))
    monkeypatch.setattr(explainer, "_lock", slots)
    order, ts = [], []

    def job(name, first):
        with explainer.slot(first=first):
            order.append(name)
        assert not getattr(explainer.PRIO, "on", False)
    with explainer.slot():
        with explainer._probe:   # skúška záberov prejde, aj keď sa práve skladá
            order.append("probe")
        ts.append(threading.Thread(target=job, args=("long", False)))
        ts[0].start()
        time.sleep(.1)
        ts.append(threading.Thread(target=job, args=("short", True)))
        ts[1].start()
        _wait(lambda: slots.prio_wait == 1)
    for t in ts:
        t.join(20)
    assert order == ["probe", "short", "long"]


def test_reused_process_number_is_not_our_render():
    """Po reštarte počítača môže mať číslo starého skladania iný program: nečaká sa naň ani sa nezastaví."""
    code = "import time; time.sleep(30)"
    other = subprocess.Popen([sys.executable, "-c", code])
    ours = subprocess.Popen([sys.executable, "-c", code, "app.render_child"])
    try:
        _wait(lambda: explainer._alive(ours.pid))
        assert not explainer._alive(other.pid)
    finally:
        for p in (other, ours):
            p.kill()
            p.wait()
    assert not explainer._alive(ours.pid)
