"""Prompts for the cash shop product icons (rpg/icons/a_<id>.webp), same painted style as gear_prompts.py.
   ICON_PROMPTS=cash_prompts python3 tools/icons/gear.py gen RAW   /   post RAW rpg/icons"""
TIER = {
    1: "Well-made item, fine materials, crisp detail.",
    2: "Precious premium item: rich materials, gold filigree, soft warm magical glow.",
    3: "Legendary premium item: ornate and radiant, intricate gold work, glowing violet diamonds, luminous magical aura.",
}
STYLE = ("Game shop item icon for a dark fantasy MMORPG, hand-painted digital art, highly detailed, rich materials with worn edges, "
         "dramatic rim light, three-quarter view, a single object, centered, fills most of the frame, no text, no letters, no numbers, "
         "no frame, no border, no ground shadow, no person, perfectly flat solid pure magenta #FF00FF background.")
ITEMS = [
    ('c_newbie', 2, "An adventurer's starter bundle: a brown leather satchel tied with a crimson ribbon, a rolled scroll, a small red potion flask and a coin purse peeking out of it."),
    ('c_bless', 3, "A radiant holy blessing medallion: a round gold sun disc with engraved rays around a glowing violet diamond, hanging from a short gold chain, beams of soft golden light."),
    ('c_bag', 2, "A sturdy expanded traveller's backpack of dark tooled leather with brass buckles, many extra side pouches and a rolled bedroll strapped on top."),
    ('c_exp', 2, "A tall elegant crystal elixir bottle with a swirling emerald and gold glowing liquid inside, a gold stopper shaped like a laurel leaf, tiny sparkles rising."),
    ('c_luck', 2, "A carved silver good-luck talisman: an ornate four-leaf clover charm with a small green gem in the centre, on a red silk cord with a tassel."),
    ('c_gold', 2, "A heavy dark crimson velvet coin pouch tied with gold cord, bulging and overflowing with shining gold coins spilling out."),
    ('c_rexp', 2, "A rolled parchment scroll sealed with a phoenix wax seal, wrapped in a gold band, faint orange-gold flame glowing from the seal."),
    ('c_box1', 1, "A closed wooden supply crate with iron bands and corner plates, rope handles, a stencil-free plain lid, a few straw strands sticking out."),
    ('c_box2', 3, "A closed ornate ancient treasure chest of black wood and gold, engraved with glowing violet runes, a gold dragon-head lock, light leaking from the seams."),
    ('c_title', 2, "A royal decree: a rolled cream parchment with a hanging red wax seal stamped with a crown and two gold silk ribbons."),
    ('c_fox', 3, "A small golden spirit fox sitting upright, glossy golden fur with white chest, fluffy tail curled around its paws, bright amber eyes, faint golden sparkle aura, cute but noble."),
    ('c_tp', 1, "A bundle of five rolled blue-sealed parchment scrolls tied together with a leather strap, a faint blue teleport rune glow on the seals."),
    ('dia1', 1, "A single large faceted violet diamond gemstone, brilliant cut, glinting."),
    ('dia2', 2, "A small handful pile of faceted violet diamond gemstones, about eight gems of different sizes, glinting."),
    ('dia3', 2, "A small open dark leather pouch spilling many faceted violet diamond gemstones."),
    ('dia4', 3, "A small open ornate gold-trimmed casket filled to the brim with faceted violet diamond gemstones, glowing."),
    ('dia5', 3, "A large open treasure chest overflowing with a heap of faceted violet diamond gemstones and some gold, radiant violet glow."),
]
def prompt(i, tier, desc):
    return f"{desc} {TIER[tier]} {STYLE}"
