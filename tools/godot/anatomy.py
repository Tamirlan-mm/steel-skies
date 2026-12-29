"""What stands behind the armour, for the game: every part of both tanks as a box, a cylinder or a
capsule, with the work it does. Out of tools/*/spec/anatomy.json (measured on the models, checked by
a second hand; where each comes from is noted there) into godot/data/anatomy_<tank>.json.

python3 tools/godot/anatomy.py
"""
import json, math, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SRC = {"tiger": "tools/tiger131/spec/anatomy.json", "t34": "tools/t34/spec/anatomy.json"}
FRAME = {"hull": 0, "turret": 1, "gun": 2, "recoil": 3}
SHAPE = {"box": 0, "cap": 1, "cyl": 2}

# unit (or key) -> the work it does. The first that fits counts. Sim/works.gd knows what hangs on each.
WORK = {
    "tiger": [
        (r"engine_head_([lr])", r"heads_\1"), (r"engine_exhaust_\w|exhaust_\w", "exhaust"), (r"engine_intake", "carbs"), (r"engine_filters", "intake"), (r"engine_governor", "governor"),
        (r"engine_(block|flywheel|damper|gearcover|sump)", "engine"), (r"engine_fancase", "vent"), (r"magneto_([lr])", r"magneto_\1"),
        (r"oil_.*", "oil"), (r"battery_([lr])$", "battery"), (r"(battery_cable|starter_leads)_\w+", "starter"), (r"starter_.*", "starter"), (r"generator|regulator", "generator"),
        (r"fuse_box|switch_box|wiring_floor$", "mains"), (r"wiring_.*", "wires"), (r"slip_ring|turret_cable|junction_box|circuit_board", "slip"), (r"emergency_battery", "reserve"),
        (r"water_pump|radiator_\w|coolant_.*", "water"), (r"fan_(gearbox_|drive_)?([lr])\d?", r"fan_\2"),
        (r"fuel_up_l", "tank_up_l"), (r"fuel_up_r", "tank_up_r"), (r"fuel_low_l", "tank_low_l"), (r"fuel_low_r", "tank_low_r"), (r"fuel_cock", "feed"),
        (r"shaft_(rear|front)", r"shaft_\1"), (r"clutch", "clutch"), (r"gearbox_ctrl|gear_selector", "gear_lever"), (r"gearbox", "gearbox"),
        (r"pto|pto_shaft|hydro.*", "trav_power"), (r"trav_gearbox", "trav_gear"), (r"trav_aux", "trav_aux"), (r"trav_.*", "trav_hand"), (r"ring", "ring"),
        (r"steering_hydr", "gear_oil"), (r"steering_.*", "steer_unit"), (r"(drive_shaft|final_drive)_([lr])", r"final_\2"), (r"brake_(linkage_|lever_)?([lr])", r"brake_\2"),
        (r"pedal_clutch", "clutch_link"), (r"pedal_gas|gas_rod", "gas"), (r"pedals|pedal_brake", "pedal_brake"),
        (r"panel|gyro|turret_clock|azimuth_drive", "dials"), (r"antenna.*", "antenna"), (r"radio_.*", "radio"), (r"intercom_.*", "intercom"),
        (r"breech_(ring|block)", "breech"), (r"breech_spring", "breech_spring"), (r"barrel|muzzle_brake", "barrel"), (r"cradle|trunnion_\w", "cradle"),
        (r"recoil_brake|recuperator|lower_cylinder", "recoil"), (r"firing_gear", "firing"), (r"recoil_guard|travel_lock", "fixture"),
        (r"elev_wheel", "elev_wheel"), (r"elev_.*", "elev"), (r"balance", "balance"), (r"sight", "sight"), (r"coax_belt|bow_mg_belts.*", "mg_ammo"), (r"coax", "coax"), (r"bow_.*", "bow"),
        (r"driver_glass|driver_visor|periscope_driver", "glass_driver"), (r"\w*glass\w*|periscope\w*", "glass"), (r"hatch_spring_.*", "fixture"), (r"hatch_.*", "lid"),
        (r"fan_turret|vent_hull", "vent"), (r"lamp_.*|headlamp_.*", "lamp"), (r"fire_bottle_.*", "bottle"),
        (r"station_([lr]\d)", r"station_\1"), (r"wheel_([lr]\d)\w", r"wheel_\1"), (r"damper_.*", "damper"), (r"(sprocket|idler|track)_([lr])", r"\1_\2"),
        (r"air_.*", "intake"), (r"smoke_trigger.*", "fixture"), (r"smoke_.*", "smoke"), (r"crew_.*", "crew"), (r".*", "fixture"),
    ],
    "t34": [
        (r"eng_(crankcase|sump)", "engine"), (r"eng_(block|head)_([lr])", r"heads_\2"), (r"eng_exhaust_\w", "exhaust"), (r"eng_intake_\w", "intake"), (r"exhaust_.*", "exhaust"),
        (r"eng_injection_pump", "inject"), (r"eng_injection_pipes", "inject_pipes"), (r"eng_governor", "governor"), (r"eng_(fuel_filter|feed_pump)|fuel_cock_main|fuel_line_feed", "feed"),
        (r"eng_oil.*|oil_.*|cool_oil.*", "oil"), (r"eng_water_pump|cool_(radiator|pipe|filler).*", "water"), (r"cool_fan", "fan_l"), (r"eng_beam.*|deck_.*", "fixture"),
        (r"eng_generator.*", "generator"), (r"eng_starter.*|wire_starter.*", "starter"), (r"eng_air_distributor|air_bottle.*|air_line", "air_start"), (r"air_(cleaner|dust|heater|duct).*", "intake"),
        (r"fuel_(front_upper|front_lower|middle)_l", "tank_left"), (r"fuel_(front_upper|front_lower|middle)_r", "tank_right"), (r"fuel_rear.*", "tank_rear"),
        (r"fuel_.*", "fuel_line"), (r"clutch_release|link_clutch|ctl_pedal_clutch", "clutch_link"), (r"clutch_.*", "clutch"),
        (r"gearbox_case", "gearbox"), (r"gearbox_selector.*|link_gears.*|ctl_gear.*", "gear_lever"),
        (r"steer_clutch_([lr])|link_steer(_rear)?_([lr])|ctl_(lever|servo)_([lr])", r"steer_\1\3\5"), (r"brake_(band|levers)_([lr])", r"brake_\2"), (r"final_(drive|cover)_([lr])", r"final_\2"),
        (r"ctl_pedal_gas|link_throttle", "gas"), (r"ctl_pedal_brake", "pedal_brake"), (r"battery_\w+_l", "battery_l"), (r"battery_\w+_r", "battery"),
        (r"wire_regulator", "generator"), (r"wire_(fusebox|mass_switch|mass_cable|epanel|battery_\w+|right_trunk)", "mains"), (r"slip_.*|wire_turret_fuses", "slip"), (r"wire_.*", "wires"),
        (r"instr_.*", "dials"), (r"extinguisher", "bottle"), (r"tpu_.*", "intercom"), (r"mg_bow_sight|mg_bow_(receiver|grip|barrel|ball)", "bow"), (r"mg_coax_(receiver|barrel|mount)", "coax"),
        (r"mg_.*|grenades|flares", "mg_ammo"), (r"sight_.*", "sight"), (r"gun_level|trav_pointer", "dials"),
        (r"gun_breech_(ring|block|tail)", "breech"), (r"gun_breech_lever", "breech_spring"), (r"gun_(cylinder|recoil|recup|brake).*", "recoil"), (r"gun_(cradle|trunnion).*", "cradle"),
        (r"gun_firing.*|fire_switches", "firing"), (r"gun_barrel", "barrel"), (r"gun_balance.*", "balance"), (r"gun_.*", "fixture"),
        (r"elev_wheel", "elev_wheel"), (r"elev_.*", "elev"), (r"trav_motor.*", "trav_power"), (r"trav_(gearbox|bracket)", "trav_gear"), (r"trav_stopper|ring_.*", "ring"), (r"trav_.*", "trav_hand"),
        (r"radio_antenna.*", "antenna"), (r"radio_.*", "radio"), (r"fan_.*", "vent"), (r"driver_prism.*", "glass_driver"), (r"peri_.*|cupola_block.*|slit_block.*", "glass"),
        (r"lid_(driver|floor|cupola|loader)", "lid"), (r"(spring|arm)_(\d)_([lr])", r"station_\3\2"), (r"wheel_(\d)_([lr])", r"wheel_\2\1"),
        (r"(sprocket|idler)(_crank)?_([lr])", r"\1_\3"), (r"track_\w+_([lr])", r"track_\1"), (r"\w*lamp\w*", "lamp"), (r"smoke_.*", "smoke"), (r"crew_.*", "crew"), (r".*", "fixture"),
    ],
}


# what of it Sim/fittings.gd shows broken, and the lid of Sim/hatches.gd it is
FIT = {
    "tiger": {"sight": "sight", "lamp_loader": "lamp_loader", "lamp_commander": "lamp_commander", "lamp_front": "lamp_front", "radio_1": "radio", "radio_2": "radio", "radio_3": "radio",
              "panel": "board", "gyro": "gyro", "gunner_glass": "glass_5", "loader_glass": "glass_6", "driver_glass": "glass_7", **{f"cupola_glass_{i}": f"glass_{i}" for i in range(5)},
              "hatch_driver": "lid_driver", "hatch_radio": "lid_radio", "hatch_loader": "loader_lid", "hatch_commander": "cupola_lid"},
    "t34": {"sight_tsh_eye": "sight", "sight_tsh_joint": "sight", "sight_tsh_head": "sight", "sight_tsh_prism": "sight", "dome_lamp_1": "lamp_gun", "dome_lamp_3": "lamp_back", "emergency_lamp": "lamp_front",
            "radio_set": "radio", "radio_sender": "radio", "instr_speed_revs": "board", "instr_panel": "board_side", "instr_air_gauge": "board_side", "slit_block_r": "glass_5", "driver_prism_l": "glass_6", "driver_prism_r": "glass_7",
            **{f"cupola_block_{i + 1}": f"glass_{i}" for i in range(5)}, "lid_driver": "lid_driver", "lid_cupola": "cupola_lid", "lid_loader": "loader_lid"},
}


def work(tank, unit):
    for pat, to in WORK[tank]:
        m = re.fullmatch(pat, unit)
        if m: return re.sub(r"\\(\d)", lambda g: m.group(int(g[1])) or "", to)


def size(p):
    if p["shape"] == "box": return 8 * p["h"][0] * p["h"][1] * p["h"][2]
    return math.pi * p["rad"] ** 2 * (math.dist(p["a"], p["b"]) + (p["rad"] if p["shape"] == "cap" else 0))


def pack(p, unit):
    r = lambda v: [round(x, 4) for x in v]
    if p["shape"] == "box":
        q = p.get("q") or [0, 0, 0, 1]
        return [unit, FRAME[p["frame"]], 0, r(p["c"]), r(p["h"])] + ([r(q)] if abs(q[3]) < 0.99999 else [])
    return [unit, FRAME[p["frame"]], SHAPE[p["shape"]], r(p["a"]), r(p["b"]), round(p["rad"], 4)]


# litres: the T-34's three groups by its manual; the Tiger's 534 shared out among its four by their size
LITRES = {"t34": {"tank_left": 200, "tank_right": 200, "tank_rear": 145}}


def litres(tank, parts):
    if tank in LITRES: return LITRES[tank]
    v = {}
    for p in parts:
        w = work(tank, p.get("unit") or p["key"])
        if w.startswith("tank_"): v[w] = v.get(w, 0) + size(p)
    return {k: round(534 * x / sum(v.values())) for k, x in v.items()}


for tank, src in SRC.items():
    d = json.load(open(os.path.join(ROOT, src)))
    units, big = {}, {}
    for p in d["parts"]:
        u = p.get("unit") or p["key"]
        w = work(tank, u)
        if u not in units or size(p) > big[u]:
            name = p["name_ru"]
            units[u] = [w, name[0].upper() + name[1:]] + ([FIT[tank][u]] if u in FIT[tank] else [])
            big[u] = size(p)
    out = {"units": units, "parts": [pack(p, p.get("unit") or p["key"]) for p in d["parts"]],
           "poses": {k: [pack(p, p.get("unit") or p["key"]) for p in v] for k, v in d["poses"].items()},
           "case": max(r.get("case", 0.571) for r in d["rounds"]),
           "rounds": {r["kind"]: round(math.dist(r["a"], r["b"]), 3) for r in d["rounds"]}, "litres": litres(tank, d["parts"])}
    path = os.path.join(ROOT, "godot", "data", f"anatomy_{tank}.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
    by = {}
    for u, v in units.items(): by.setdefault(v[0], []).append(u)
    print(tank, len(out["parts"]), "parts,", os.path.getsize(path) // 1024, "KB")
    if "-v" in sys.argv:
        for w in sorted(by): print("  %-13s %s" % (w, " ".join(by[w])[:230]))
