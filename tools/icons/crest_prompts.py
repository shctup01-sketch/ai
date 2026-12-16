"""Guild (혈맹) crest emblems: rpg/icons/a_cr_<id>.webp.  ICON_PROMPTS=crest_prompts python3 tools/icons/gear.py gen|post"""
STYLE = ("Heraldic guild crest emblem for a dark fantasy MMORPG, painted on a kite-shaped heater shield of dark blackened iron with a worn gold rim and rivets, "
         "hand-painted digital art, highly detailed, dramatic rim light, strictly front view, centered, the shield fills most of the frame, "
         "no text, no letters, no banner ribbon, no frame, no ground shadow, perfectly flat solid pure magenta #FF00FF background.")
ITEMS = [
    ('cr_wolf', 1, "The shield field is deep crimson with a snarling grey wolf head in silver."),
    ('cr_dragon', 1, "The shield field is black with a coiled gold dragon breathing a small flame."),
    ('cr_rose', 1, "The shield field is dark purple with a blood-red rose wrapped in black thorns."),
    ('cr_swords', 1, "The shield field is navy blue with two crossed silver longswords under a small gold crown."),
    ('cr_raven', 1, "The shield field is ash grey with a black raven with spread wings and a red eye."),
    ('cr_sun', 1, "The shield field is split white and gold with a radiant golden sun with a stern face."),
    ('cr_skull', 1, "The shield field is black with a bone-white horned skull and two crossed bones, eerie green glow in the eyes."),
    ('cr_tree', 1, "The shield field is dark green with an ancient silver oak tree with spreading roots."),
]
def prompt(i, tier, desc):
    return f"{desc} {STYLE}"
