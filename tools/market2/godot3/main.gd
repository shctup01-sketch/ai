extends Spatial
# market.glb 를 Godot 3.5 로 띄워 게임과 같은 카메라(직교, 0.5 라디안)로 찍는다.
#   godot3 --path godot3 -- <glb> <out prefix> <all|ground|props> <place.json> [x0 z0 x1 z1] [px/m]
const X0 = 58.0
const X1 = 126.0
const Z0 = 206.0
const Z1 = 294.0
const PITCH = 0.5
var ppm = 40.245
var vp
var cam
func arg(): 
	var a = OS.get_cmdline_args(); var o = []; var on = false
	for s in a:
		if on: o.append(s)
		if s == "--shoot": on = true
	return o
func _ready():
	var A = arg(); var doc = PackedSceneGLTF.new(); var root = doc.import_gltf_scene(A[0], 0, 1000.0, 0)
	vp = Viewport.new(); vp.own_world = true; vp.transparent_bg = true; vp.render_target_update_mode = Viewport.UPDATE_ALWAYS; vp.render_target_v_flip = true; vp.usage = Viewport.USAGE_3D; vp.hdr = true; vp.shadow_atlas_size = 4096; vp.msaa = Viewport.MSAA_4X; add_child(vp); vp.add_child(root)
	var env = Environment.new(); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0, 0, 0, 0); env.ambient_light_color = Color(0.70, 0.75, 0.84); env.ambient_light_energy = 0.37; env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES_FITTED if OS.get_environment("ACES") == "1" else Environment.TONE_MAPPER_LINEAR; env.tonemap_exposure = 1.0
	env.ssao_enabled = true; env.ssao_radius = 0.55; env.ssao_intensity = 2.2; env.ssao_radius2 = 0.12; env.ssao_intensity2 = 1.6; env.ssao_quality = Environment.SSAO_QUALITY_HIGH; env.ssao_blur = Environment.SSAO_BLUR_3x3; env.ssao_light_affect = 0.25
	var we = WorldEnvironment.new(); we.environment = env; vp.add_child(we)
	var sun = DirectionalLight.new(); sun.light_color = Color(1.0, 0.93, 0.82); sun.light_energy = 1.30; sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight.SHADOW_ORTHOGONAL; sun.directional_shadow_max_distance = 140; sun.shadow_bias = 0.03; sun.shadow_contact = 0.0; vp.add_child(sun); sun.look_at_from_position(Vector3(-18.4, 22, -1.41), Vector3.ZERO, Vector3.UP)
	var fill = DirectionalLight.new(); fill.light_color = Color(0.72, 0.78, 0.88); fill.light_energy = 0.12; vp.add_child(fill); fill.look_at_from_position(Vector3(10, 9, 4), Vector3.ZERO, Vector3.UP)
	cam = Camera.new(); cam.projection = Camera.PROJECTION_ORTHOGONAL; cam.keep_aspect = Camera.KEEP_WIDTH; cam.near = 1; cam.far = 130; cam.rotation = Vector3(-PITCH, 0, 0); vp.add_child(cam); cam.current = true
	if A.size() > 7: ppm = float(A[8]) if A.size() > 8 else ppm
	var M = []; find(root, M); print("meshes ", M.size())
	var SP = sin(PITCH)
	if A[2] == "props":
		var f = File.new(); f.open(A[3], File.READ); var pl = parse_json(f.get_as_text()); f.close(); var meta = {}
		for m in M: m.visible = false
		for p in pl:
			if not p["solid"] and not p.has("top"): continue
			var m = null
			for q in M: if q.name == p["n"] or q.get_parent().name == p["n"]: m = q
			if m == null:
				print("none ", p["n"])
				continue
			m.visible = true; var bb = m.get_transformed_aabb(); var b = [bb.position.x, 1e9, bb.end.x, -1e9]
			for y in [bb.position.y, bb.end.y]:
				for z in [bb.position.z, bb.end.z]:
					var v = z * SP - y * cos(PITCH)
					b[1] = min(b[1], v)
					b[3] = max(b[3], v)
			var o = [(X0 + X1) / 2, (Z0 + Z1) / 2 * SP]; b = [floor((b[0] + o[0]) * ppm - 3) / ppm, floor((b[1] + o[1]) * ppm - 3) / ppm, ceil((b[2] + o[0]) * ppm + 3) / ppm, ceil((b[3] + o[1]) * ppm + 3) / ppm]
			yield(shoot(b, A[1] + p["n"] + ".png"), "completed"); meta[p["n"]] = b; m.visible = false
		f.open(A[1] + "meta.json", File.WRITE); f.store_string(to_json(meta)); f.close()
	else:
		if A[2] == "ground":
			for m in M:
				if not flat(m.name) and not flat(m.get_parent().name): m.cast_shadow = GeometryInstance.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		var B = [X0, Z0 * SP, X1, Z1 * SP]
		if A.size() > 7: B = [float(A[4]), float(A[5]) * SP, float(A[6]), float(A[7]) * SP]
		yield(shoot(B, A[1] + ".png"), "completed")
	get_tree().quit()
func flat(n): return n.begins_with("ground") or n.begins_with("grass") or n.begins_with("planks") or n.begins_with("rug")
func find(n, M):
	if n is MeshInstance: M.append(n)
	for c in n.get_children(): find(c, M)
# 큰 그림은 조각으로 나눠 두 배 크기로 찍고 줄인다
func shoot(b, out):
	var W = int(round((b[2] - b[0]) * ppm)); var H = int(round((b[3] - b[1]) * ppm)); var T = 1024; var S = 2; var img = Image.new(); img.create(W, H, false, Image.FORMAT_RGBA8)
	var y = 0
	while y < H:
		var x = 0
		while x < W:
			var w = min(T, W - x); var h = min(T, H - y); var g = 8
			vp.size = Vector2((w + 2 * g) * S, (h + 2 * g) * S); cam.size = (w + 2 * g) / ppm
			var u = b[0] + (x + w / 2.0) / ppm - (X0 + X1) / 2; var v = -(b[1] + (y + h / 2.0) / ppm - (Z0 + Z1) / 2 * sin(PITCH))
			cam.translation = Vector3(u, 0, 0) + Vector3(0, cos(PITCH), -sin(PITCH)) * v + Vector3(0, sin(PITCH), cos(PITCH)) * 65
			for i in range(3): yield(get_tree(), "idle_frame")
			yield(VisualServer, "frame_post_draw")
			var im = vp.get_texture().get_data(); im.convert(Image.FORMAT_RGBA8); im.resize(w + 2 * g, h + 2 * g, Image.INTERPOLATE_LANCZOS); img.blit_rect(im, Rect2(g, g, w, h), Vector2(x, y)); x += w
		y += min(T, H - y)
	img.save_png(out); print("saved ", out, " ", W, "x", H)
