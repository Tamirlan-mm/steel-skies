class_name Gfx extends RefCounted
## How much of the picture is drawn: five levels from the weakest machine to the best picture, and every part of it by itself.
## The last level is the picture as it was made, with nothing left out. What hides a tank hides it at every level: corn that
## is sown thinner is as much wider, hedges and smoke stay as they are.

## the parts, by their names in Menu; see WORDS in ui/desk/pages_settings.gd for what their numbers mean
const KEYS := ["sharp", "upscale", "smooth", "shade", "shadows", "plants", "trees", "textures"]
const LEVELS := {
	1: {"sharp": 0.50, "upscale": 0, "smooth": 1, "shade": 0, "shadows": 0, "plants": 0, "trees": 0, "textures": 0},
	2: {"sharp": 0.65, "upscale": 0, "smooth": 1, "shade": 0, "shadows": 1, "plants": 0, "trees": 1, "textures": 1},
	3: {"sharp": 0.80, "upscale": 0, "smooth": 2, "shade": 1, "shadows": 2, "plants": 1, "trees": 1, "textures": 1},
	4: {"sharp": 1.00, "upscale": 0, "smooth": 2, "shade": 1, "shadows": 3, "plants": 2, "trees": 2, "textures": 2},
	5: {"sharp": 1.00, "upscale": 0, "smooth": 3, "shade": 2, "shadows": 3, "plants": 2, "trees": 2, "textures": 2},
}
const THICK := [0.5, 0.7, 1.0]               ## share of the tufts, by "plants"
const FAR := [0.45, 0.7, 1.0]                ## share of the distance to which a tree keeps its better shape, by "trees"
const LOD := [4.0, 2.0, 1.0]                 ## points of the picture by which a simpler shape may be out
## the sun's shadows: points of their picture, m they reach, parts they are cut in, how soft they are
const SUN := [[], [2048, 130.0, 2, RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW], [2048, 260.0, 4, RenderingServer.SHADOW_QUALITY_SOFT_LOW], [4096, 420.0, 4, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM]]
const CAPS := [0, 30, 60, 90, 120, 144]      ## frames a second and no more, by "cap"
const ENOUGH := 12.5                         ## ms the card may take for a frame, for a level to be let be

static var drop := 0                         ## how many times every large picture is halved


## The level all of whose parts these are; 0: none, the player has his own.
static func level_of(set_: Dictionary) -> int:
	for l: int in LEVELS:
		if KEYS.all(func(k: String) -> bool: return is_equal_approx(float(LEVELS[l][k]), float(set_[k]))): return l
	return 0


## Where to begin on a machine that has never run the game: what the card is by its kind. Main measures it afterwards.
static func guess() -> int:
	if DisplayServer.get_name() == "headless": return 5
	match RenderingServer.get_video_adapter_type():
		RenderingDevice.DEVICE_TYPE_DISCRETE_GPU: return 4
		RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU: return 2
	return 1


## The picture on the screen, whatever is in it.
static func screen(v: Viewport, m: Menu) -> void:
	v.scaling_3d_scale = m.sharp
	# FSR 2 smooths the edges itself, out of the frames before
	var second := m.upscale == 1 and m.sharp < 0.999
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR if m.sharp > 0.999 else Viewport.SCALING_3D_MODE_FSR2 if second else Viewport.SCALING_3D_MODE_FSR
	v.msaa_3d = Viewport.MSAA_DISABLED if second else [Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][m.smooth] as Viewport.MSAA
	v.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if m.smooth == 1 and not second else Viewport.SCREEN_SPACE_AA_DISABLED
	v.mesh_lod_threshold = LOD[m.trees]
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_MEDIUM if m.shade == 2 else RenderingServer.ENV_SSAO_QUALITY_VERY_LOW, true, 0.5, 2 if m.shade == 2 else 1, 50.0, 300.0)
	if _pace != [m.cap, m.vsync]:         # only when it is another one: some tests have a pace of their own
		_pace = [m.cap, m.vsync]
		Engine.max_fps = CAPS[m.cap]
		if DisplayServer.get_name() != "headless": DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if m.vsync else DisplayServer.VSYNC_DISABLED)
	drop = 2 - m.textures
	soft = m.smooth == 3 and not second
	Effects.halves = 1 if m.plants == 2 else 2


## The land may be out by several points of the picture, a tank may not: who plays on a weak machine shall know a tank
## from a shed as far off as anybody else.
static func keep_shape(tank: Node3D, m: Menu) -> void:
	for o: Node in tank.find_children("*", "GeometryInstance3D", true, false): (o as GeometryInstance3D).lod_bias = LOD[m.trees]


## The shader of corn and weeds. Its soft edges are reckoned out of four samples to a point of the picture and cost more than all
## the rest of the field; with fewer samples there is next to nothing to be seen of them, and it is drawn without.
static func crop() -> Shader:
	var whole: Shader = load("res://shaders/crop.gdshader")
	if soft: return whole
	if _plain == null:
		_plain = Shader.new()
		var code := whole.code
		for q: String in [", alpha_to_coverage", "	ALPHA_ANTIALIASING_EDGE = cut * 0.75;", "	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(colour, 0));"]:
			assert(q in code)
			code = code.replace(q, "")
		_plain.code = code
	return _plain

static var soft := true
static var _plain: Shader


## A picture from a file, as large as is wanted: of a compressed one only the smaller steps are read, so that the rest
## never comes to the card at all.
static func tex(path: String) -> Texture2D:
	if drop <= 0: return load(path)
	var key := "%s %d" % [path, drop]
	var had: Texture2D = (_small[key] as WeakRef).get_ref() if _small.has(key) else null
	if had: return had
	var t := _cut(path, drop)
	if t == null: return load(path)
	_small[key] = weakref(t)
	return t

static var _small := {}
static var _pace := [0, true]                ## as project.godot has it


const LEAST := 512          ## points: what is no larger stays as it is

## The file of an imported picture: "GST2", version, width, height, ..., at 36: how it is kept (0: as the card reads it),
## its size again, how many steps, the format; then the steps, the largest first.
static func _cut(path: String, times: int) -> Texture2D:
	var c := ConfigFile.new()
	if c.load(path + ".import") != OK: return null
	var from := ""
	for k: String in ["path", "path.bptc", "path.s3tc"]:
		if from == "": from = c.get_value("remap", k, "")
	var f := FileAccess.open(from, FileAccess.READ) if from.ends_with(".ctex") else null
	if f == null or f.get_length() < 52 or f.get_buffer(4).get_string_from_ascii() != "GST2": return null
	f.seek(36)
	if f.get_32() != 0: return null
	var w := f.get_16()
	var h := f.get_16()
	var steps := f.get_32()
	var kind := f.get_32() as Image.Format
	while times > 0 and mini(w, h) >> times < LEAST: times -= 1
	if times <= 0 or steps < times or not kind in [Image.FORMAT_DXT1, Image.FORMAT_DXT5, Image.FORMAT_RGTC_R, Image.FORMAT_RGTC_RG, Image.FORMAT_BPTC_RGBA]: return null
	var block := 8 if kind in [Image.FORMAT_DXT1, Image.FORMAT_RGTC_R] else 16
	var skip := 0
	for i in times: skip += ceili((w >> i) / 4.0) * ceili((h >> i) / 4.0) * block
	f.seek(52 + skip)
	return ImageTexture.create_from_image(Image.create_from_data(w >> times, h >> times, true, kind, f.get_buffer(f.get_length() - 52 - skip)))
