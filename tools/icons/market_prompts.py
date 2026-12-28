"""Prompts for the marketplace (거래소) icons, same painted style as gear_prompts.py.
   ICON_PROMPTS=market_prompts python3 tools/icons/gear.py gen RAW   /   post RAW rpg/icons"""
TIER = {
    2: "Precious well-crafted object: rich materials, brass and gold detail, soft warm lantern glow.",
}
STYLE = ("Game UI icon for a dark fantasy MMORPG, hand-painted digital art, highly detailed, rich materials with worn edges, "
         "dramatic rim light, three-quarter view, a single object group, centered, fills most of the frame, no text, no letters, no numbers, "
         "no frame, no border, no ground shadow, no person, no hands, perfectly flat solid pure magenta #FF00FF background.")
ITEMS = [
    ('mk_logo', 2, "An old merchant's brass balance scale with two hanging pans, one pan holding a small stack of gold coins and the other a red gemstone, ornate engraved pillar."),
    ('mk_trade', 2, "Two leather coin purses tied with cord leaning against each other beside a rolled parchment trade contract sealed with red wax, a few gold coins in front."),
    ('mk_sold', 2, "A small heavy dark leather money bag tied with gold cord, gold coins heaped around it, a brass merchant's token on top."),
]
def prompt(i, tier, desc):
    return f"{desc} {TIER[tier]} {STYLE}"
