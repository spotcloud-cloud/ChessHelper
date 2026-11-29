import time
import tkinter as tk
import main, vision, gui

LABELS = {"untimed": "Off", "rapid": "Rapid", "blitz": "Blitz", "bullet": "Bullet"}
DESCS = {
    "untimed": "Uses your own timing settings.",
    "rapid":   "Quicker thinking and clicking.",
    "blitz":   "Fast: about 0.15 s thinking per move.",
    "bullet":  "As fast as it goes. May misclick on slow PCs.",
}
# gap = pause between the two board reads, poll = how often it checks while the bot thinks
PRESETS = {
    "untimed": None,
    "rapid":  dict(think_time=0.40, move_speed=0.20, click_gap=0.25, click_hold=0.06,
                   after_move_delay=0.70, gap=0.25, poll=0.60),
    "blitz":  dict(think_time=0.15, move_speed=0.10, click_gap=0.12, click_hold=0.05,
                   after_move_delay=0.30, gap=0.15, poll=0.35),
    "bullet": dict(think_time=0.08, move_speed=0.06, click_gap=0.07, click_hold=0.04,
                   after_move_delay=0.20, gap=0.08, poll=0.20),
}
CHOICES = list(PRESETS)
KEYS = ("think_time", "move_speed", "click_gap", "click_hold", "after_move_delay")
STATE = {"gap": 0.35, "poll": 1.0}

# ---- register the new setting so the GUI builds a variable and a settings row for it
_entry = ("time_control", "Time control", str, CHOICES, None,
          "Off = your own timing settings. Rapid, Blitz and Bullet make it think and click faster "
          "while running (your saved settings are not changed).")
main.SETTINGS.insert(1, _entry)
main.SPEC["time_control"] = _entry
main.DEFAULTS["time_control"] = "untimed"
main.CFG.setdefault("time_control", "untimed")
gui.CHOICE_LABELS.update(LABELS)
gui.GROUPS[0][1].insert(1, "time_control")

# ---- faster board stability check (same logic as main.stable_state, adjustable gap)
def _stable_state(tpl):
    a = vision.read_state(tpl)
    time.sleep(STATE["gap"])
    b = vision.read_state(tpl)
    if (a["placement"], a["wab"]) != (b["placement"], b["wab"]):
        return None
    for k in ("mover_white", "check_white"):
        if b[k] is None:
            b[k] = a[k]
    return b
main.stable_state = _stable_state

# ---- the short polling sleeps (0.4 s and 0.8 s in main.py) shrink in fast modes
_orig_sleep_check = main.sleep_check
def _sleep_check(seconds):
    if STATE["poll"] != 1.0 and seconds in (0.4, 0.8):
        seconds = seconds * STATE["poll"]
    _orig_sleep_check(seconds)
main.sleep_check = _sleep_check

# ---- apply the preset for the duration of a run, then restore
def _wrap(fn):
    def wrapper(*a, **k):
        name = main.CFG.get("time_control", "untimed")
        p = PRESETS.get(name)
        if not p:
            return fn(*a, **k)
        saved = {key: main.CFG[key] for key in KEYS}
        main.CFG.update({key: p[key] for key in KEYS})
        STATE["gap"], STATE["poll"] = p["gap"], p["poll"]
        print(f"Time control: {LABELS[name]} (think {p['think_time']} s, "
              f"click gap {p['click_gap']} s, wait after move {p['after_move_delay']} s)")
        try:
            return fn(*a, **k)
        finally:
            main.CFG.update(saved)
            STATE["gap"], STATE["poll"] = 0.35, 1.0
    wrapper.__name__ = fn.__name__
    return wrapper

main.run = _wrap(main.run)
main.auto_puzzles = _wrap(main.auto_puzzles)

# ---- picker card on the Play page, above the stat cards
_orig_build_play = gui.App.build_play

def _build_play(self):
    _orig_build_play(self)
    right = self.pages["play"].winfo_children()[1]
    stats = right.winfo_children()[0]
    card = self.card(right)
    card.pack(fill="x", before=stats, pady=(0, gui.px(14)))
    tk.Label(card, text="TIME CONTROL", bg=gui.PANEL, fg=gui.MUTED, font=gui.F(11, True)).pack(
        anchor="w", padx=gui.px(14), pady=(gui.px(10), gui.px(6)))
    gui.Segmented(card, self.vars["time_control"], [(k, LABELS[k]) for k in CHOICES],
                  seg_w=62, height=38).pack(anchor="w", padx=gui.px(11))
    desc = tk.Label(card, text="", bg=gui.PANEL, fg=gui.MUTED, font=gui.F(12), anchor="w",
                    justify="left", wraplength=gui.px(250))
    desc.pack(anchor="w", padx=gui.px(14), pady=(gui.px(6), gui.px(12)))

    def update(*_):
        desc.configure(text=DESCS.get(self.vars["time_control"].get(), ""))
    self.vars["time_control"].trace_add("write", update)
    update()

gui.App.build_play = _build_play