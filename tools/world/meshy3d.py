"""Market props as Meshy text-to-3D models (preview -> refine -> GLB), rendered later by the prop forge (forge5_market.js).
  python3 tools/world/meshy3d.py [ids...]     # paid: preview + refine per model; task ids kept in tools/world/meshy/tasks.json, so a
                                               # rerun waits on what it already paid for. The GLBs are git-ignored (tools/world/meshy/<id>.glb)."""
import sys, os, json, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meshy'); os.makedirs(D, exist_ok=True)
CLI = ['npm', 'exec', '--yes', '--package=meshy-cli@0.4.0', '--', 'meshy']; TAIL = ['--output-schema', 'v1', '--format', 'json', '--no-update-check']
STYLE = ("Game-ready prop for a dark medieval fantasy MMORPG, realistic hand-crafted look, weathered and well used, rich believable materials, "
         "single object standing on the ground, no base plate, no ground slab, no people, no text, no letters.")
NSTYLE = "Game-ready character for a dark medieval fantasy MMORPG, realistic, A-pose, arms away from the body, no weapon, no base."
TEXK = {'rk_crystal': "Realistic natural quartz: pale clear translucent crystal with milky inner fractures and bright edges, on rough grey stone; no moss, no text.",
        'rk_ice': "Realistic glacier ice: pale blue-white with frosted surfaces, darker blue depths, trapped bubbles; no text.",
        'rk_': "Realistic natural rock like a photogrammetry scan: neutral grey limestone and granite, fine mineral grain, subtle cracks and weathering, darker dusty crevices; no moss, no lichen, no plants, no text."}
TEX = "Weathered dark medieval fantasy materials: aged oak wood, rusted wrought iron, faded dyed canvas, worn stone; muted earthy palette with a few rich accent colours; no text."
A = {
 'rk_stalag_a': "A cluster of five limestone stalagmites rising from a cave floor: tall tapering dripstone cones of different heights fused together at their bases, ribbed wet flowstone surface, small drip cups at the tips. About 2.5 metres tall.",
 'rk_stalag_b': "One massive knobbly stalagmite with two smaller stalagmites leaning against its base, thick dripstone with flowing ridges and bulges like melted wax, a few fallen stone chips around it. About 3 metres tall.",
 'rk_boulder_a': "A large weathered cave boulder of grey limestone, rounded mass broken by sharp flat fracture faces, deep cracks, two small rocks resting at its foot. About 2.5 metres wide.",
 'rk_boulder_b': "A split angular granite boulder broken into two big halves leaning against each other, sharp fresh fracture faces and rounded weathered outer edges, chips of stone at the base. About 3 metres wide.",
 'rk_boulder_c': "A low flat-topped slab boulder of layered sedimentary rock with clear bedding lines, chipped broken edges and a crack through the middle. About 3 metres wide and 1.2 metres tall.",
 'rk_outcrop_a': "A low rocky outcrop of broken limestone slabs and blocks piled together, jagged angular fractures, rubble and small stones around the base. About 6 metres wide and 2.5 metres tall.",
 'rk_outcrop_b': "A wide low ridge of weathered grey bedrock breaking out of the ground, tilted layered strata, deep cracks, loose stones along its sides. About 7 metres wide and 2 metres tall.",
 'rk_crag_a': "A tall jagged rock crag in a cave: several sharp vertical rock spires grown together into one mass, deep fissures between them, fallen boulders around the base. About 11 metres wide and 7 metres tall.",
 'rk_crag_b': "A massive broken rock formation of stepped ledges and fractured blocky columns, overhanging shelves, rubble and boulders piled around its base. About 12 metres wide and 8 metres tall.",
 'rk_cliff_a': "A long section of rugged cave cliff wall: a steep rock face with vertical fissures, overhangs and narrow ledges, scree and boulders piled along its foot, seen from the front. About 16 metres long, 3 metres deep and 10 metres tall.",
 'rk_cliff_b': "A gently curved wall of layered sedimentary cliff rock with deep horizontal cracks and jutting slabs, a fallen rock pile at its foot, seen from the front. About 16 metres long, 3 metres deep and 10 metres tall.",
 'rk_stone_a': "A small group of three angular rocks lying on the ground, the biggest knee high, grey stone with sharp fracture faces and weathered edges. About 1.2 metres wide.",
 'rk_crystal_a': "A cluster of large quartz crystals growing out of a broken rock base: long six-sided crystal prisms with pointed tips fanning out in different directions, clear pale crystal. About 2.5 metres tall.",
 'rk_crystal_b': "A tall crystal spire: one great six-sided crystal column with many smaller pointed crystals crowded around its base on a cracked rock, clear pale crystal. About 4 metres tall.",
 'rk_icespire': "A tall jagged spire of glacier ice with sharp broken facets, layered compressed ice, broken ice chunks heaped around its base. About 4.5 metres tall.",
 'mk_stall_a': "A medieval fantasy armourer's market stall: sturdy dark timber booth with a deep crimson canvas awning, a wooden mannequin stand wearing a steel breastplate and chainmail at one side, steel helmets, gauntlets and leather armour pieces neatly laid on the counter, two heater shields with painted crests hanging on the back boards. About 3 metres wide.",
 'mk_stall_b': "A medieval fantasy alchemist's potion market stall: dark timber booth with a deep teal and gold canvas awning, tiered wooden shelves crowded with glass potion bottles and flasks of glowing red and blue liquid, corked vials in wooden racks, rolled parchment scrolls with wax seals and a few leather-bound spell books on the counter, a brass scale. About 3 metres wide.",
 'mk_stall_c': "A medieval fantasy weaponsmith's market stall: dark timber booth with a charcoal grey canvas awning, a tall wooden weapon rack at the back densely filled with longswords, battle axes, spears, a war hammer and a longbow, daggers and short swords laid out on a dark cloth on the counter, a quiver of arrows and a wizard's staff leaning at the side. About 3 metres wide.",
 'mk_vend': "A compact merchant's display stand for one adventurer trader: a sturdy dark wooden counter cabinet with a small purple and gold canopy on two carved posts, on top a displayed steel longsword on a stand, a small round shield, a row of red and blue glass potion bottles and rolled scrolls, an open strongbox of gold coins, a hanging brass lantern. About 1.8 metres wide.",
 'mk_vend_s': "A small humble street trader's stall for one adventurer: a plain weathered oak trestle table covered with a faded indigo cloth, a simple slanted plank shelf behind, on it a short sword, a dagger, a few leather gloves, a row of small red potion flasks and two rolled scrolls, a small wooden coin box, one wooden post with a tiny oil lantern. No roof. About 1.3 metres wide.",
 'mk_vend_l': "A grand luxurious merchant pavilion stall for a rich adventurer trader: a long carved dark walnut counter with gilded gold trim and lion-head corners, a tall rich royal purple velvet canopy with gold fringe and tassels on four gilded twisted posts topped with small gold finials and purple pennants, on display a polished knight's plate helmet on a stand, a gleaming longsword and a jewelled greatsword on a rack, a crest shield, rows of glowing red, blue and green potion bottles, glowing magic scrolls, an open gold-filled treasure chest, two hanging brass lanterns. About 2.6 metres wide.",
 'mk_fountain': "A grand ornate stone town-square fountain: a wide round octagonal basin of carved grey stone with water, a tall central pedestal with three tiers of shell-shaped bowls, topped by a stone statue of a robed queen holding a lantern aloft, moss in the cracks. About 7 metres wide.",
 'mk_lamp': "A tall wrought iron medieval street lamp post with a decorative scrolled bracket holding one hanging glass lantern with a candle, on a square stone foot. About 3.5 metres tall.",
 'mk_crates': "A pile of merchant goods: stacked wooden crates with iron corners, two oak barrels, burlap sacks of grain and a coil of rope, arranged together as one group. About 2 metres wide.",
 'mk_tent': "A large medieval merchant pavilion tent: square canvas tent with a peaked roof in faded crimson and gold stripes, scalloped valance edge, front flaps tied open showing carpets and cushions inside, wooden poles with small pennant flags on top. About 5 metres wide.",
 'mk_gate': "A grand medieval stone market archway gate: two thick square stone pillars joined by a carved round arch, iron lanterns on brackets on both pillars, a wooden hanging sign board with a carved balance scale symbol under the arch, ivy on one side. About 7 metres wide and 7 metres tall.",
 'mk_cart': "A medieval merchant's covered wagon: four large wooden spoked wheels, wooden cargo bed loaded with crates and barrels, a curved off-white canvas cover on hoops, a wooden shaft at the front, no horse. About 4 metres long.",
 'mk_board': "A medieval town notice board: a wooden frame with a small shingled roof on two posts, covered with pinned parchment notices and wanted posters with no readable text. About 2.2 metres tall.",
 'mk_wall': "A straight section of a medieval town wall: grey weathered stone block masonry with a crenellated parapet on top, a few moss patches, a small iron torch bracket, a single long straight segment with flat cut ends. About 8 metres long, 1.5 metres thick and 5 metres tall.",
 'mk_bench': "A long carved stone park bench with a curved backrest and lion paw feet, weathered grey stone with moss. About 2.2 metres long.",
 'mk_planter': "A large square stone flower planter box with carved rim, filled with soil, red and purple flowers and a small trimmed shrub. About 1.6 metres wide.",
 'mk_banner': "A tall wooden pole with an iron crossbar holding a long hanging cloth banner in deep purple with gold trim and a gold embroidered balance-scale emblem, the banner gently waving, on a heavy stone foot. About 6 metres tall.",
 'npc_mkguide': "A market herald of a dark medieval fantasy city, full body human man in his forties standing straight: a deep burgundy wool doublet with gold trim over a cream linen shirt, a short dark green shoulder cape with a brass clasp, brown leather belt with a coin purse and a brass key ring, dark trousers and leather boots, a feathered dark cap, trimmed beard, empty hands, realistic adult proportions.",
 'lm_menhir': "An ancient weathered standing stone: one tall rough grey granite menhir slab leaning very slightly, faint worn spiral rune carvings on its face, patches of yellow lichen and green moss, a few fallen small stones and grass tufts at its foot. About 3.2 metres tall, 1.3 metres wide.",
 'lm_shrine': "A small old roadside wayside shrine: a squat weathered stone pillar with an arched niche holding a small hooded saint statue with folded hands, a little sloped slate roof cap on top, a melted candle stub and a few wilted wildflowers left at its foot, moss in the joints. About 2.3 metres tall.",
 'lm_wagon': "An abandoned broken wooden farm wagon lying tipped over on its side, one large spoked wheel broken off and lying flat beside it, two torn burlap grain sacks spilled on the ground, weathered grey planks, rusted iron fittings, grass growing through. About 4 metres long.",
 'lm_wreck': "The wreck of a small wooden fishing boat stranded and half buried in sand on its keel, rotten hull planks missing on one side showing the curved ribs, a snapped short mast with a scrap of torn grey sail, a frayed rope and an old net draped over the side. About 6 metres long.",
 'lm_bigstump': "A massive ancient broken tree stump, hollow and jagged at the top where the trunk snapped long ago, thick gnarled roots spreading over the ground, mossy dark bark, clusters of shelf fungi and small brown mushrooms growing on it. About 3 metres wide and 2.4 metres tall.",
 'lm_woodcamp': "An abandoned woodcutter's spot in a forest: a wide tree-stump chopping block with a rusty woodcutter's axe stuck in it, a neat waist-high stack of split firewood logs beside it held by two stakes, wood chips scattered on the ground. About 3 metres wide.",
 'lm_idol': "A huge ancient stone idol head half sunk into the ground up to its chin, a weathered stern face with closed eyes and a broken nose, deep cracks, thick moss on the crown, a few reeds and ferns growing at its base. About 2.6 metres tall.",
 'lm_cairn': "A tall trail-marker cairn of flat grey field stones carefully stacked into a tapering pile, a few stones fallen at the foot, lichen on the stones, a faded red cloth strip tied around the top stone. About 1.8 metres tall.",
 'mk_well': "A round medieval stone well with a wooden roof frame, a crank with rope and a wooden bucket. About 2.5 metres wide.",
 'lg_log_a': "A fallen old oak trunk lying flat on the ground: thick gnarled irregular log with rough deeply furrowed dark bark, both ends jagged and splintered, no branches, patches of green moss and small brown shelf fungi along its side, a few grass tufts against it. About 4 metres long, 0.7 metres thick, lying horizontal.",
 'lg_log_b': "A rotting hollow fallen log lying flat on the ground: thick old trunk with bark peeling off in strips showing pale weathered grey wood, one end broken open and hollow, the other end a ragged splintered break, no branches, thick green moss on top, small mushrooms at its base. About 3.5 metres long, lying horizontal.",
 'lg_log_c': "A large sun-bleached dead tree trunk lying on the ground: silver-grey cracked weathered wood, slightly twisted irregular shape, one end a ragged broken stump with a few short torn roots, the other end splintered, no branches, lichen patches. About 4.5 metres long, lying horizontal.",
 'lm_minecart': "An abandoned rusty iron mine cart on a short broken section of wooden-sleepered rail track, the cart half full of dark ore rocks with a few glinting copper veins, one wheel off the rail, a discarded pickaxe leaning on it. About 2.2 metres long.",
 'lm_ruinwall': "A ruined corner of a collapsed medieval stone cottage: two broken rough fieldstone walls meeting at a corner with an empty window hole, jagged broken tops, a fallen charred roof beam, rubble heaped at the foot, ivy and moss. About 4 metres wide, 3 metres tall.",
 'lm_charred': "A dead burnt tree: a thick black charred trunk split down the middle, cracked bark with faint glowing orange embers deep in the cracks, a few short broken black branches, ash at its roots. About 4.5 metres tall.",
 'lm_beastskull': "The huge bleached skull of a giant horned beast half sunk into dry cracked earth, long curved horns, empty eye sockets, cracked weathered bone, a few ribs sticking out of the ground behind it. About 3.5 metres long.",
 'lm_mourner': "A weathered grey stone statue of a hooded mourning woman standing with bowed head and hands clasped in prayer, cracked and chipped stone, dark streaks of age and moss, on a low square worn plinth. About 2.6 metres tall.",
 'lm_gibbet': "A grim medieval gibbet: a tall weathered dark wooden post with an arm, an empty rusted iron hanging cage swinging from a chain, crows perched on the arm, a few stones at its foot. About 4 metres tall.",
 'lm_orctotem': "A crude brutal orc war totem: a thick rough tree trunk pole carved with snarling faces, topped with a horned beast skull, hung with bones, tattered red-brown hide strips and rusty iron blades, lashed with rope, stuck in a mound of rocks. About 4 metres tall.",
 'lm_ballista': "A broken abandoned wooden siege ballista: heavy timber frame on two wheels, one wheel broken, snapped bow arm, a frayed rope, a giant iron-tipped bolt lying beside it, weathered and scorched. About 3.5 metres long.",
 'lm_giantsword': "An enormous ancient broken greatsword of a fallen giant stuck point-down deep into the ground at a slight tilt, pitted dark rusty iron blade with a broken jagged tip, a crossguard with worn engravings, leather-wrapped hilt rotted, rocks cracked around where it entered the earth. About 4.5 metres tall above the ground.",
 'lm_sunkstatue': "The upper half of a toppled giant stone king statue lying tilted in a shallow marsh, a crowned bearded head and one shoulder above the water line, covered in moss, algae and dripping vines, cracked weathered stone. About 3.5 metres wide.",
 'lm_signpost': "A weathered wooden crossroads signpost: a tall leaning post with three arrow-shaped wooden boards pointing different ways with no text, a small iron lantern hanging from a hook, a pile of stones at its foot. About 3 metres tall.",
 'lm_watchfire': "An abandoned stone watch-fire brazier: a large wrought-iron fire basket on a short round stone pillar, cold black coals inside, scorch marks, a broken spear and a dented helmet leaning at its base. About 2.4 metres tall.",
 'lm_lizardtotem': "A tribal lizardman swamp totem: a tall crooked driftwood pole carved with a reptile head on top, hung with animal skulls, green and teal feathers, fish bones and woven reed charms, set in a mound of mud and stones. About 3.8 metres tall.",
 'lm_searock': "A natural sea-worn rock arch on the shore: dark weathered stone forming a small arch, crusted with barnacles, seaweed and pale lichen near the base, a few smooth pebbles around. About 4 metres wide, 3 metres tall.",
 'lm_anchor': "A giant rusted iron ship anchor half buried at an angle in the ground, one fluke sticking up, a heavy corroded chain trailing from its ring, barnacles and dried seaweed stuck to it. About 3.5 metres tall.",
 'lm_obelisk': "An ancient weathered red sandstone obelisk, slightly leaning and half buried in sand, carved with worn abstract symbols and a sun disc (no letters), chipped corners, a broken top. About 4.5 metres tall.",
 'lm_sandribs': "The huge bleached ribcage and spine of a giant desert serpent arching out of the sand in a row of curved ribs, a long skull with fangs at one end resting on the ground. About 6 metres long.",
 'lm_saltpillar': "A natural salt crystal formation: a cluster of tall white and pale pink cube-faceted salt columns rising from a crusted salt flat, crystalline edges, a few fallen salt chunks. About 3 metres tall.",
 'lm_crystal': "A large cluster of glowing translucent blue-violet magic crystals erupting from dark rock, several long pointed hexagonal shards at different angles, faint inner glow, small shards scattered around. About 3.5 metres tall.",
 'lm_frozenknight': "A knight in full plate armour frozen solid inside a tall block of clear blue glacial ice, standing with a sword raised, frost and icicles on the ice, snow piled at the base. About 3 metres tall.",
 'lm_iceshrine': "A small ruined northern stone shrine: three thick standing stone slabs with a capstone, carved with knotwork (no letters), heavily frosted, long icicles hanging, snow drifts against it. About 2.8 metres tall.",
 'lm_witchaltar': "A sinister witch's ritual altar in a dark forest: a rough black stone slab on two stones, covered in melted candles, a goat skull, dried herbs and a small cauldron, a circle of stones around it, purple-tinted moss. About 2.4 metres wide.",
 'lm_thornarch': "A twisted arch of gnarled dead black thorny vines and roots growing out of the ground and curling over into an archway, long sharp thorns, a few dark red withered leaves. About 4 metres tall.",
 'lm_burnthouse': "The burnt-out frame of a small medieval timber house: blackened charred posts and roof beams still standing, a stone chimney intact, collapsed half-burnt planks and ash piles inside, faint smoke. About 5 metres wide.",
 'lm_lavaspire': "A jagged black obsidian volcanic rock spire with glowing orange lava veins running through its cracks, sharp glassy edges, cooled lava rock around the base. About 4.5 metres tall.",
 'lm_dragonskull': "The enormous ancient skull of a dragon lying on the ground, long horned crest, huge jaw with fangs, cracked grey-brown bone, rocks and dirt partly covering it. About 6 metres long.",
 'lm_warbanner': "A tattered black war banner on a tall broken wooden spear pole stuck in a heap of rubble, the torn black cloth with a faded dark red sigil shape (no letters), a broken shield and a dented helmet at its foot. About 4.5 metres tall.",
 'lm_mistlantern': "A tall old carved stone lantern of a misty shrine path: a square stone post with a lantern housing on top with a faint pale glow, moss and lichen, a few stone steps at its base. About 2.8 metres tall.",
 'dg_goblinfire': "A crude goblin cave campfire: a ring of rough stones around glowing embers and burning logs, a wooden spit with a roasting boar leg over it, two tree-stump stools, a dented cooking pot, scattered bones and a ragged hide rug. About 2.8 metres wide.",
 'dg_oreheap': "A kobold miners' ore pile in a mine: a heap of dark rock and glinting copper and silver ore chunks, two rusty pickaxes and a shovel stuck in it, a wooden bucket of ore and a small oil lantern on a crate. About 2.5 metres wide.",
 'dg_sarcophagus': "An ancient stone sarcophagus in a crypt: a long carved grey stone coffin on a low stepped base, the lid carved with the effigy of a sleeping knight holding a sword on his chest, cracked corners, cobwebs and dust, a few melted candles on the steps. About 2.8 metres long.",
 'dg_arcane': "A wizard tower's arcane pedestal: a carved dark stone pedestal with silver runic inlay (no letters) holding a floating glowing pale blue crystal orb, stacks of old leather books and scrolls and a brass astrolabe around its base. About 2 metres tall.",
 'dg_dragonegg': "A dragon's nest in a volcanic cave: three large scaly dragon eggs, dark red and black with glowing orange cracks, nestled in a ring of blackened rocks, charred bones and warm embers. About 2.6 metres wide.",
 'dg_cage': "A rusted iron prison cage in a dungeon: a tall square cage of thick iron bars on a stone floor, the barred door hanging open, a heavy chain and broken shackles, scattered straw and a skeleton slumped inside. About 2.4 metres tall.",
 'dg_bonepile': "A huge heap of bones in a dragon's lair: skulls of men and beasts, long ribs, broken armour, a rusted helmet, a few gold coins glinting, a giant dragon claw resting on the pile. About 3 metres wide.",
 'dg_darkaltar': "A dark obsidian altar of a black dragon cult: a jagged black glassy stone slab on a stepped base, carved with a dragon wing motif (no letters), dark purple glowing crystals growing from its corners, chains and old dried blood stains. About 2.6 metres wide.",
}
def cli(*a):
    out = subprocess.run(CLI + list(a) + TAIL, capture_output=True, text=True).stdout
    return json.loads(out[out.index('{'):])
TF = os.path.join(D, 'tasks.json'); T = json.load(open(TF)) if os.path.exists(TF) else {}
def save(): json.dump(T, open(TF, 'w'), indent=1)
import time
def one(i):
    time.sleep(list(A).index(i) % 4 * 6)
    glb = os.path.join(D, i + '.glb')
    if os.path.exists(glb): return i, 'kept'
    t = T.setdefault(i, {})
    if 'pre' not in t:
        r = cli('text-to-3d', 'create', '--mode', 'preview', '--prompt', (A[i] + ' ' + (NSTYLE if i.startswith('npc_') else STYLE))[:600], *(['--pose-mode', 'a-pose'] if i.startswith('npc_') else []), '--async')
        if not r.get('ok'): return i, 'preview create failed ' + json.dumps(r.get('error'))[:200]
        t['pre'] = r['result']['submission']['task_id']; save()
    r = cli('text-to-3d', 'wait', t['pre'], '--timeout', '1200'); s = ((r.get('result') or {}).get('task') or {}).get('status')
    if s != 'SUCCEEDED': return i, 'preview ' + str(s) + ' ' + json.dumps(r.get('error'))[:200]
    if 'ref' not in t:
        r = cli('text-to-3d', 'create', '--mode', 'refine', '--preview-task-id', t['pre'], '--texture-prompt', next((v for k, v in TEXK.items() if i.startswith(k)), TEX), '--texture-resolution', '2k', '--enable-pbr', 'false', '--async')
        if not r.get('ok'): return i, 'refine create failed ' + json.dumps(r.get('error'))[:200]
        t['ref'] = r['result']['submission']['task_id']; save()
    r = cli('text-to-3d', 'wait', t['ref'], '--timeout', '1800'); k = (r.get('result') or {}).get('task') or {}
    if k.get('status') != 'SUCCEEDED': return i, 'refine ' + str(k.get('status')) + ' ' + json.dumps(r.get('error'))[:200]
    u = (k.get('model_urls') or {}).get('glb')
    if not u: return i, 'no glb url ' + json.dumps(list(k.keys()))
    urllib.request.urlretrieve(u, glb); return i, 'ok %d KB' % (os.path.getsize(glb) // 1024)
ids = sys.argv[1:] or list(A)
# one submission at a time first so the CLI's token refresh is not raced, then the waits run side by side
with ThreadPoolExecutor(4) as ex:
    for i, st in ex.map(one, ids): print(i, st, flush=True)
