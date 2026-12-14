"""Prompts for the armour and accessory icons (rpg/icons/a_<item id>.webp).
Each entry is (item id, tier 1-3, description). The tier sets how plain or ornate the piece is, so gear looks better as it gets stronger.
tools/icons/gear.py turns these into icons."""
TIER = {
    1: "Humble starter-tier gear: plain, worn, simply made, muted colours, no gems, no glow.",
    2: "Well-crafted mid-tier gear: finer materials, engraved trim, metal fittings, a confident richer look.",
    3: "Legendary high-tier gear: ornate and imposing, intricate engraving, precious inlay, a subtle magical glow.",
}
STYLE = ("Game inventory item icon for a dark fantasy MMORPG, hand-painted digital art, highly detailed, rich materials with worn edges, "
         "dramatic rim light, three-quarter front view, a single empty piece of equipment floating with no body inside, no mannequin, no person, "
         "centered, fills most of the frame, no text, no frame, no border, no ground shadow, perfectly flat solid pure magenta #FF00FF background.")
KIND = {
    'ar': "body armour torso piece", 'hm': "piece of headgear", 'ck': "cloak hanging open seen from the back with its clasp at the top",
    'sh': "undershirt garment", 'gl': "single glove", 'bt': "single boot seen from the side", 'sd': "shield seen from the front",
    'nk': "necklace with its chain forming a loop", 'rg': "finger ring", 'er': "single earring", 'bl': "belt coiled in a loop with its buckle in front",
}
ITEMS = [
    # ---- robes
    ('ar_robe', 1, "A plain undyed linen robe, coarse grey-beige cloth with a rope belt and patched sleeves."),
    ('ar_sap', 1, "A simple cloth robe stained amber and green by tree sap, with bark-brown trim and a wooden toggle."),
    ('ar_web', 2, "A pale grey robe woven from spider silk, cobweb lace patterns across the chest, a small spider brooch."),
    ('ar_shroud', 2, "A burial shroud robe of tattered ashen cloth with faded funeral embroidery and bone pins, ghostly and ragged."),
    ('ar_spirit', 2, "A flowing spirit robe of teal and white cloth with glowing pale-green rune embroidery and feather charms."),
    ('ar_frostrobe', 3, "A frost robe of ice-blue and white brocade, fur collar, silver snowflake embroidery, frozen crystals on the shoulders."),
    ('ar_abyss', 3, "An abyssal robe of deep black and indigo cloth with layered mantle, violet glowing eye sigils and gold chains."),
    ('ar_witch', 3, "A witch's ceremonial gown-robe of dark purple velvet with black lace, moon and thorn embroidery in silver, a crescent brooch."),
    # ---- leather
    ('ar_tough', 1, "A tough boiled leather jerkin, plain brown hide with crude stitching and two buckled straps."),
    ('ar_swamp', 1, "A swamp leather armour vest of dark green-brown reptile hide, damp and mossy, laced with reed cord."),
    ('ar_wolf', 2, "A wolf hide armour, grey wolf pelt over studded leather, wolf fangs hanging from the collar."),
    ('ar_fur', 2, "An ash-grey fur armour, thick shaggy grey fur over hardened leather plates with iron rings."),
    ('ar_bear', 2, "A bear hide armour, heavy dark brown bear fur with a broad shoulder mantle, bear claws as clasps, thick leather belts."),
    ('ar_ranger', 3, "A forest warden's chainmail hauberk of fine frost-silver rings under a deep green leather tabard with silver leaf emblems."),
    ('ar_yeti', 3, "A yeti hide armour of thick white fur with pale blue leather plates and carved ice-bone toggles, frost on the edges."),
    ('ar_shadow', 3, "A shadow leather armour, sleek black fitted leather with dark violet stitching, hidden blades, smoke-dark buckles, assassin style."),
    # ---- metal
    ('ar_plate0', 1, "An apprentice iron breastplate cuirass, dull hammered iron with leather straps and rivets."),
    ('ar_scale', 1, "A scale armour vest of small overlapping dull iron scales on a leather backing, simple shoulder flaps."),
    ('ar_chain', 2, "A riveted iron chainmail shirt with short sleeves, leather collar and a buckled belt."),
    ('ar_bone', 2, "A bone armour cuirass built from a ribcage and lashed bones over dark leather, skull fragments on the shoulders."),
    ('ar_orc', 2, "An orc chain armour, crude heavy dark-steel chain with jagged plates, tusks, red war paint and a hide collar."),
    ('ar_oath', 2, "A silver oath plate cuirass, bright polished silver with a blue enamel oath crest on the chest and modest pauldrons."),
    ('ar_steel', 2, "A knightly steel plate cuirass with layered pauldrons, polished steel, brass trim and a fluted chest."),
    ('ar_fsilver', 3, "A frost-silver plate cuirass, pale blue-white metal with elegant curved pauldrons, sapphire inlay and icy filigree."),
    ('ar_obsid', 3, "An obsidian plate cuirass of glossy black volcanic glass plates with sharp facets, gold edging and faint purple inner glow."),
    ('ar_fallen', 3, "A fallen knight order's plate cuirass, jagged black plates with glowing crimson cracks, spiked pauldrons and a tattered dark red tabard."),
    # ---- helms
    ('hm_cap', 1, "A simple brown leather cap with ear flaps and a chin strap."),
    ('hm_iron', 1, "A plain round iron helmet with a nose guard and rivets, slightly dented."),
    ('hm_bone', 2, "A helmet made from a large beast skull with bone plates lashed on by sinew."),
    ('hm_orc', 2, "A crude orc helmet of dark iron with two short horns, jagged cheek plates and red war paint."),
    ('hm_seal', 2, "An iron helmet engraved with a glowing blue sealing rune circle on the brow, with a chain aventail."),
    ('hm_dex', 2, "A hunter's hood of supple green-brown leather with a feather and a silver clasp."),
    ('hm_con', 2, "A sturdy round iron helm with a red crest ridge and thick reinforced bands."),
    ('hm_int', 2, "A scholar's circlet-crown of blue cloth and thin gold band with a single sapphire on the brow."),
    ('hm_steel', 2, "A steel knight's close helm with a hinged visor with breathing slits and brass trim."),
    ('hm_chief', 3, "An orc war chief's helm of black steel with huge curved horns, a tusked face guard and a red horsehair crest."),
    ('hm_fsilver', 3, "A frost-silver winged helm, pale blue-white metal with swept wings and a sapphire on the brow."),
    ('hm_witch', 3, "A witch's tall pointed hat of dark purple cloth with a crooked tip, wide brim, silver moon buckle and black feathers."),
    ('hm_shadow', 3, "A shadow hood of black leather with a face mask, violet stitching and a small dark gem."),
    ('hm_wknight', 3, "A witch knight's great helm of black obsidian with a tall crown of thorns, narrow glowing violet eye slit and purple plume."),
    ('hm_fallen', 3, "A fallen knight order's helm, jagged black steel with crimson glowing eye slits, a broken horned crest and red tatters."),
    # ---- cloaks
    ('ck_travel', 1, "A traveller's cloak of plain brown wool, frayed hem, a simple wooden toggle."),
    ('ck_star', 1, "A dark blue cloth cloak sprinkled with small embroidered pale stars, tied with a cord."),
    ('ck_wolf', 2, "A cloak made of an ash-grey wolf pelt, the wolf's head as a shoulder piece, leather ties."),
    ('ck_ranger', 2, "A forest warden's cloak of deep green cloth with leaf-shaped layered edges and a silver leaf clasp."),
    ('ck_guard', 2, "A city guard's cloak of royal blue heavy cloth with gold border and a brass lion clasp."),
    ('ck_hydra', 3, "A cloak of iridescent green-teal hydra scales, layered like shingles, with a fanged clasp."),
    ('ck_shadow', 3, "A shadow cloth cloak of black fabric that fades into smoke at the ragged hem, violet lining and a dark gem clasp."),
    ('ck_dk', 3, "A death knight's cloak of heavy black cloth with torn edges, crimson lining, skull clasp, spiked steel mantle and red embers."),
    # ---- shirts
    ('sh_linen', 1, "A plain off-white linen shirt with lace-up collar and rolled sleeves."),
    ('sh_ranger', 2, "A forest warden's shirt of soft green cloth with leather lacing and a small silver leaf at the collar."),
    ('sh_oath_s', 2, "A quilted white under-tunic of a knightly order with red trim and a small red fist crest on the chest."),
    ('sh_oath_d', 2, "A quilted white under-tunic of a knightly order with green trim and a small green feather crest on the chest."),
    ('sh_oath_i', 2, "A quilted white under-tunic of a knightly order with blue trim and a small blue eye crest on the chest."),
    # ---- gloves
    ('gl_leather', 1, "A plain brown leather glove with simple stitching."),
    ('gl_smith', 1, "A blacksmith's thick long-cuffed leather glove, scorched and soot-stained, with reinforced palm."),
    ('gl_bear', 2, "A bear paw glove, dark brown fur with real bear claws on the fingers and leather wrist wrap."),
    ('gl_archer', 2, "An archer's three-finger shooting glove of fine leather with a bracer and a bone thumb ring."),
    ('gl_steel', 2, "A steel plate gauntlet with articulated fingers and brass rivets."),
    ('gl_witch', 3, "A witch's long silk glove, dark purple with black lace cuff, silver moon embroidery and a ring over the glove."),
    ('gl_fsilver', 3, "A frost-silver gauntlet, pale blue-white metal with elegant fluted plates and a sapphire on the back of the hand."),
    ('gl_giant', 3, "A frost giant's massive gauntlet of rough ice-crusted steel with icicles and glowing blue runes."),
    ('gl_fallen', 3, "A fallen knight order's gauntlet of jagged black steel with clawed fingers and crimson glowing cracks."),
    # ---- boots
    ('bt_leather', 1, "A plain brown leather boot with a folded cuff and laces."),
    ('bt_dog', 1, "A rough boot of patchy tan wild-dog hide with fur trim and crude stitching."),
    ('bt_iron', 1, "An iron-plated boot, dull iron shin and toe plates over leather."),
    ('bt_swamp', 2, "A tall wading boot of dark green reptile hide, waxed and mossy, with reed lacing."),
    ('bt_steel', 2, "A steel plate sabaton and greave with articulated plates and brass trim."),
    ('bt_yeti', 2, "A thick boot of white yeti fur with pale leather straps and bone toggles."),
    ('bt_shadow', 3, "A shadow boot of sleek black soft leather with silent padded sole, violet stitching and a hidden blade."),
    ('bt_lava', 3, "A lava-walker boot of charred black leather with cooled magma plates and glowing orange cracks in the sole."),
    ('bt_fallen', 3, "A fallen knight order's sabaton of jagged black steel with spikes and crimson glowing cracks."),
    # ---- shield
    ('sd_wood', 1, "A round wooden shield of plain planks with an iron boss and iron rim."),
    # ---- necklaces
    ('nk_tooth', 1, "A crude necklace of a few animal teeth on a leather cord."),
    ('nk_str', 2, "An amulet of strength, a bronze pendant shaped like a clenched fist holding a red garnet, on a thick chain."),
    ('nk_dex', 2, "An amulet of agility, a silver pendant shaped like a feather with a green emerald, on a fine chain."),
    ('nk_con', 2, "An amulet of vitality, a gold pendant shaped like a heart-shaped shield with an orange amber stone, on a chain."),
    ('nk_int', 2, "An amulet of intellect, a silver pendant shaped like an open eye with a blue sapphire pupil, on a chain."),
    ('nk_wis', 2, "An amulet of wisdom, a gold pendant shaped like a crescent moon holding a white pearl, on a chain."),
    ('nk_fang', 3, "A necklace of hunger, a large bloodstained beast fang set in dark iron with a glowing red ruby, on a spiked chain."),
    ('nk_shadow', 3, "A shadow necklace, a black diamond pendant in a thorned dark silver setting leaking violet smoke, on a thin black chain."),
    # ---- rings
    ('rg_hunter', 1, "A hunter's ring, a simple bronze band engraved with an arrow."),
    ('rg_guard', 2, "A ring of protection, a broad silver band bearing a tiny shield crest with a blue stone."),
    ('rg_mana', 2, "A ring of mana, a silver band with a glowing blue oval sapphire."),
    ('rg_claw', 2, "A werewolf claw ring, a dark iron band gripping a curved black claw."),
    ('rg_archer', 2, "A skeleton archer's thumb ring carved from yellowed bone with a groove and faint carvings."),
    ('rg_orc', 2, "An orc steel ring, a thick crude dark-steel band with a tusk motif and red stone."),
    ('rg_golem', 3, "A golem core ring, a heavy stone and bronze band holding a glowing orange rune core."),
    ('rg_frost', 3, "A ring of frost mana, a frost-silver band of ice crystals holding a glowing pale-blue diamond."),
    # ---- earrings
    ('er_sap', 1, "An earring with a single drop of amber tree sap on a small bronze hook."),
    ('er_bone', 2, "A shaman's earring of small carved bones and a feather on a hook."),
    ('er_crystal', 2, "A crystal earring, a clear faceted quartz shard in a silver setting."),
    ('er_curse', 3, "A cursed wood earring, a twisted black thorn-wood charm with a glowing sickly green gem."),
    ('er_flame', 3, "A guardian's flame earring, a gold setting holding a fiery orange gem with a tiny flame inside."),
    # ---- belts
    ('bl_leather', 1, "A plain brown leather belt with an iron buckle and a small pouch."),
    ('bl_bear', 2, "A bear hide belt of dark brown fur-lined leather with a bear-claw buckle."),
    ('bl_warrior', 2, "A warrior's wide leather war belt with steel plates and a round steel buckle."),
    ('bl_yeti', 2, "A yeti hide belt of white fur and pale leather with a carved bone buckle."),
    ('bl_troll', 2, "A troll hide belt of thick warty grey-green hide with crude iron rings and a bone toggle."),
    ('bl_orc', 2, "An orc captain's belt of black leather with jagged dark-steel plates, tusks and a skull buckle."),
    ('bl_giant', 3, "A giant's girdle, an enormous thick belt of layered leather and bronze with a huge rune-carved stone buckle."),
    ('bl_fire', 3, "A fire spirit belt of dark red leather with a glowing ember-orange gem buckle and flame-shaped gold fittings."),
    ('bl_water', 3, "A water spirit belt of deep blue leather with a glowing aqua gem buckle and wave-shaped silver fittings."),
    ('bl_wind', 3, "A wind spirit belt of pale grey-white leather with a glowing pale green gem buckle and feather-shaped silver fittings."),
    ('bl_earth', 3, "An earth spirit belt of brown leather with a glowing amber gem buckle and leaf and stone bronze fittings."),
    ('bl_chief', 3, "A chieftain's belt of dark leather with gold plates, beast fangs, feathers and a large horned gold buckle."),
]
def prompt(i, tier, desc):
    return f"{desc} It is a {KIND[i.split('_')[0]]}. {TIER[tier]} {STYLE}"
