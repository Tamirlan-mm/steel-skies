# Engine probe (Godot 4.8, Jolt): not the game

- `springs.gd`: 57 t on 16 ray springs. Settles 0.1000 m deep, the sum says 0.100.
- `crew/`: a host that owns the physics and two clients, driver and gunner, in one tank. 50 ms each way, 2 % of the state packets lost, all on one machine. Each seat may send only its own orders. `check.py` compares what each client drew with the host's truth: worst 0.7 mm and 0.006 degrees; the gun stayed within 0.13 degrees of its target while the other player drove; button to seeing the shot 183 to 200 ms.

Run: `godot --headless --path crew -- host <out>`, then `driver` and `gunner` the same way, then `python check.py <out>`.
