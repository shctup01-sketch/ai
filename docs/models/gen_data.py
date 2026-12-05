# -*- coding: utf-8 -*-
# Builds data.json for the 드라엔 model prompt page.
import json, os
D = os.path.dirname(os.path.abspath(__file__))
mons = {m['name']: m for m in json.load(open(os.path.join(D, 'mons.json')))}

STYLE = ("stylized semi-realistic dark-fantasy MMORPG, hand-painted PBR textures, "
         "readable silhouette from a high isometric camera")
STYLE_C = STYLE[0].upper() + STYLE[1:]
NEG_BASE = ("multiple characters, base, pedestal, ground plane, background, scenery, text, logo, "
            "extra limbs, fused fingers, floating parts, blurry texture, photorealistic skin pores")
RIG = {
 'humanoid': '사람형: Meshy 자동 리깅(Humanoid)으로 바로 돼요.',
 'quad': '네발짐승: Tripo 자동 리깅에서 네발(Quadruped)을 고르세요. Meshy에 네발 리깅이 보이면 그걸 써도 돼요.',
 'other': '특수 골격: Tripo 자동 리깅에서 맞는 골격(거미·뱀·새·날개 달린 짐승 등)을 고르세요. 맞는 게 없으면 리깅 없이 올려 주세요.',
 'none': '리깅 없이 그대로 올려 주세요. 몸 전체를 흔들고 튀기는 간단한 움직임으로 맞춰 볼게요.',
}

def base_prompt(subject, h, pal, feat, pose, extra=''):
    p = 'T-pose with arms straight out to the sides, legs slightly apart' if pose == 'T' else \
        'neutral standing pose, all feet flat on the ground, head facing forward'
    if pose == 'float':
        p = 'neutral floating pose, arms spread to the sides, facing forward'
    if pose == 'coil':
        p = 'neutral resting pose, body laid out in a loose S-curve, head raised and facing forward'
    return (f"{subject}. Full body, {p}, single character, centered, facing the camera, "
            f"no base, no pedestal, no background. Scale: {h}. "
            f"Game-ready low-poly, about 10-20k triangles, one mesh, textures baked in. "
            f"Color palette: {pal}. Distinct features: {feat}. {extra}{STYLE_C}.")

def var_prompt(base_en, desc, pal):
    return (f"Retexture this {base_en} model as {desc}. Keep the exact same mesh, pose and proportions; "
            f"change only colors, materials and painted details. Color palette: {pal}. "
            f"{STYLE_C}.")

entries = []
def add(**k):
    entries.append(k)

def P_for(name, lvl=None, typ=None, force=None):
    if force: return force
    m = mons.get(name)
    lv = m['lv'] if m else lvl
    t = m['type'] if m else typ
    if t == '정예': return 4
    return 2 if lv <= 30 else 3

P1 = {'어린 늑대', '회색 늑대', '굶주린 늑대'}

# ------------------------------------------------------------- monsters
# family: (id, base monster name, base_en, rig, pose, subject, height, palette, features, neg_extra, base_note,
#          [ (variant name, desc, palette, note, scale) ... ])
FAM = []
def fam(*a): FAM.append(a)

fam('wolf', '회색 늑대', 'gray wolf', 'quad', 'stand',
    'A lean gray forest wolf monster, feral and menacing',
    'body about 1.5 m long, 0.85 m tall at the shoulder (a 1.8 m human for reference)',
    'ash gray and charcoal fur, pale belly, amber eyes',
    'bristling neck ruff, long muzzle with visible fangs, bushy tail, dark claws', '',
    '늑대 가족의 기본 모델이에요. 한 번 잘 만들어 두면 색만 바꿔 계속 써요.',
    [('어린 늑대', 'a young juvenile wolf with soft light-gray fur and bigger innocent-looking eyes', 'light gray and cream fur, warm brown eyes', '밝은 털로 바꾸고 게임에서 작게 써요.', 0.7),
     ('떠돌이 들개', 'a scruffy stray wild dog with patchy fur and a torn ear', 'dusty brown, tan patches, dirty white paws', '지저분한 갈색 들개예요. 정예라 조금 크게 써요.', 0.9),
     ('잿빛 하이에나', 'a spotted ash-colored hyena-like scavenger beast', 'ash gray with dark brown spots, black mane stripe', '몸은 늑대 그대로, 점무늬로 하이에나처럼 보이게 해요.', 0.95),
     ('잿빛 늑대', 'a canyon wolf dusted with ash, soot-black stripes and glowing ember eyes', 'soot black and ash gray, ember-orange eyes', '잿빛 협곡의 정예 늑대예요.', 1.15),
     ('굶주린 들개', 'a starving feral dog with ribs showing through mangy fur', 'mud brown, bare pinkish skin patches', '갈비뼈가 보이는 굶주린 들개예요.', 0.9),
     ('굶주린 늑대', 'a gaunt starving wolf with visible ribs, matted dark fur and red-rimmed eyes', 'dark brown-gray fur, dried blood red accents', '지금 마을 근처에 나오는 늑대라 P1이에요(설계서상 Lv35 정예).', 1.1),
     ('설원 늑대', 'a snow wolf with thick white fur and frost on its back', 'snow white, icy blue fur tips, pale blue eyes', '눈처럼 흰 늑대예요.', 1.0),
     ('그림자 늑대', 'a shadow wolf with smoky near-black fur and glowing purple eyes', 'near-black violet fur, glowing purple eyes and wisps', '마녀의 숲의 그림자 늑대예요.', 1.05),
     ('들여우', 'a small red field fox with a fluffy white-tipped tail', 'orange-red fur, white chest and tail tip, black legs', '여우 색으로 칠하고 게임에서 작게 써요.', 0.6),
     ('평원 하이에나', 'a sandy plains hyena with brown spots', 'sandy tan with dark brown spots, black muzzle', '잿빛 하이에나와 무늬 색만 달라요.', 0.95),
     ('거인 사냥개', 'a huge war hound with a painted spiked iron collar and scarred hide', 'dark brown hide, iron gray collar, red scars', '거인이 기르는 큰 사냥개예요.', 1.25),
     ('거대 늑대', 'a giant dire wolf with a dark shaggy mane', 'dark brown-black fur, gray muzzle, yellow eyes', '대형이라 게임에서 크게 써요.', 1.5),
     ('안개 늑대', 'a pale ghostly mist wolf with blue-gray fur that looks half translucent', 'pale blue-gray, white mist wisps, cyan eyes', '안개 계곡의 유령 같은 늑대예요.', 1.0),
     ('모래 늑대', 'a desert sand wolf with short tan fur and dark stripes', 'sand tan, dark brown stripes, golden eyes', '사막의 짧은 털 늑대예요.', 1.0),
     ('빙설 표범', 'a snow leopard-like ice beast with gray rosette spots on white fur', 'white fur, gray rosettes, pale green eyes', '늑대 몸에 표범 무늬를 입혀요. 표범다운 모양이 꼭 필요하면 따로 만들어도 돼요.', 1.0),
     ('피의 늑대', 'a blood-red wolf with crimson matted fur and dark red eyes', 'crimson and maroon fur, black claws', '피의 숲의 붉은 늑대예요.', 1.05),
     ('불꽃 하운드', 'a hellish fire hound with charred black hide and glowing lava-orange cracks', 'charred black, glowing orange-red cracks', '불탄 털에 용암 금이 간 사냥개예요.', 1.1),
    ])
fam('rat', '들쥐', 'giant rat', 'quad', 'stand',
    'A large field rat monster', 'body about 0.5 m long plus tail (a 1.8 m human for reference)',
    'brown-gray fur, pink tail and paws, beady red eyes', 'oversized incisors, hunched back, long naked tail', '',
    '가장 먼저 만나는 몬스터예요.',
    [('강 수달', 'a sleek river otter with wet-looking dark-brown fur and a pale chest', 'dark chocolate brown, cream chest', '들쥐 몸을 수달 색으로 칠해 크게 써요.', 1.4)])
fam('rabbit', '초원 토끼', 'meadow hare', 'quad', 'stand',
    'A slightly oversized meadow hare monster', 'about 0.5 m long (a 1.8 m human for reference)',
    'warm tan fur, white belly and tail, dark eye rims', 'long upright ears, strong hind legs, tiny horn nub on its forehead', '',
    '귀 모양 때문에 따로 만들어요.', [])
fam('boar', '숲 멧돼지', 'wild boar', 'quad', 'stand',
    'A wild forest boar', 'body about 1.4 m long, 0.9 m tall at the shoulder',
    'dark brown bristly fur, ivory tusks, black hooves', 'big curved tusks, bristle ridge along the spine, mud-caked legs', '',
    '멧돼지 가족 기본 모델이에요.',
    [('들판 멧돼지', 'a lean field boar with tawny-yellow bristles and chipped tusks', 'tawny yellow-brown, dirty ivory tusks', '누런 털의 들판 멧돼지예요.', 1.0),
     ('검은 멧돼지', 'a black thorn boar with jet-black fur, thorny bramble patterns and glowing red eyes', 'jet black, dark green thorns, red eyes', '검은 가시밭의 멧돼지예요.', 1.2)])
fam('ram', '늙은 숫양', 'old ram', 'quad', 'stand',
    'An old wild ram', 'body about 1.3 m long, 0.9 m tall at the shoulder',
    'dirty cream wool, dark gray face and legs, ochre horns', 'massive curled horns, thick wool coat, scarred face', '',
    '양·산양·들소·엘크가 이 모델을 같이 써요. 뿔 모양은 그대로이고 색으로 구분해요.',
    [('들양', 'a fluffy clean white field sheep, horns painted pale and plain', 'clean white wool, pink-gray face', '하얀 들양이에요. 조금 작게 써요.', 0.85),
     ('절벽 산양', 'a cliff mountain goat with a short gray-brown coat', 'gray-brown coat, dark horns, white chin beard', '짧은 털 산양이에요.', 1.0),
     ('잿빛 들소', 'a huge shaggy ash-gray bison', 'ash gray and dark brown shaggy fur, black horns', '대형이라 크게 써요.', 1.8),
     ('서리 엘크', 'a frost elk with a frosted white-blue coat and icicles hanging from its fur', 'frosted white and pale blue, ice-blue horns', '대형이라 크게 써요.', 1.6)])
fam('bear', '굶주린 곰', 'starving bear', 'quad', 'stand',
    'A starving brown bear on all fours', 'body about 2.2 m long, 1.3 m tall at the shoulder',
    'ragged dark brown fur, gray muzzle, black claws', 'gaunt ribs, ragged patchy fur, huge claws, open snarling mouth', '',
    '곰은 하나뿐이라 따로 만들어요.', [])
fam('snake', '풀숲 뱀', 'snake', 'other', 'coil',
    'A grass snake monster', 'about 2 m long, head raised about 0.5 m',
    'grass green with dark olive bands, yellow belly', 'raised head, fangs, slit eyes, small hood', '',
    '뱀 가족 기본 모델이에요(뱀 골격).',
    [('은비늘 뱀', 'a silver-scaled reed snake with a pale gray belly', 'silver and steel blue scales, white belly', '은빛 비늘 뱀이에요.', 1.3),
     ('바다뱀', 'a sea snake with teal and black bands', 'teal and black bands, pale belly', '줄무늬 바다뱀이에요.', 1.3),
     ('용암 거인 뱀', 'a giant lava serpent with black obsidian scales and glowing magma cracks', 'obsidian black, glowing orange magma cracks', '대형이라 아주 크게 써요.', 4.0)])
fam('toad', '독두꺼비', 'poison toad', 'quad', 'stand',
    'A fat poison toad monster', 'about 0.7 m tall sitting, 0.9 m long',
    'sickly green and yellow warts, purple poison sacs', 'bulging eyes, warty skin, glowing poison glands on its back', '',
    '늪의 왕 두꺼비의 지정 몬스터예요.',
    [('늪 개구리', 'a slimy swamp frog with smooth spotted skin', 'olive green with dark spots, pale yellow belly', '매끈한 늪 개구리예요. 작게 써요.', 0.7),
     ('늪 거인 개구리', 'a giant mossy swamp frog', 'moss green and brown, algae patches', '대형이라 크게 써요.', 2.0)])
fam('worm', '갈대 거머리', 'giant leech', 'other', 'coil',
    'A giant swamp leech monster', 'about 1 m long',
    'slimy dark olive with a red underside', 'round toothed sucker mouth, segmented glossy body', '',
    '거머리·모래 벌레·얼음 웜이 같이 써요.',
    [('모래 벌레', 'a huge desert sandworm with armored sandy plates and a circular toothed maw', 'sand yellow plates, pink-red maw', '대형이라 아주 크게 써요. 붉은 모래 여왕의 지정 몬스터예요.', 5.0),
     ('얼음 웜', 'a pale ice worm covered in frost crystals', 'pale blue-white, icy translucent tips', '대형이라 아주 크게 써요.', 4.0)])
fam('goblin', '늪 고블린', 'goblin', 'humanoid', 'T',
    'A small swamp goblin', 'about 1.1 m tall',
    'mossy green skin, brown rags, bone trinkets', 'long pointed ears, big hooked nose, crooked teeth, hunched stance, empty hands with no weapon', '',
    '고블린 가족 기본 모델이에요. 무기는 소품으로 따로 붙여요.',
    [('곡식 도둑 고블린', 'a field goblin thief with a sackcloth hood and straw stuck in its rags', 'yellow-green skin, sackcloth brown, straw yellow', '풍차 들판의 고블린이에요.', 1.0),
     ('동굴 고블린', 'a pale cave goblin with soot-smeared leather scraps', 'pale gray-green skin, soot black leather', '고블린 동굴의 고블린이에요.', 1.0),
     ('고블린 투석꾼', 'a goblin slinger with a red headband and a pouch of stones painted on the belt', 'green skin, red headband, brown leather', '돌 던지기는 게임 효과로 넣어요.', 1.0),
     ('고블린 주술 견습생', 'a goblin apprentice shaman with blue tribal paint and painted feathers', 'green skin, blue tribal paint, feather colors', '지팡이는 게임에서 손에 붙여요.', 1.0),
     ('고블린 주술사', 'a goblin shaman with a painted skull mask and glowing purple runes on the skin', 'dark green skin, bone white, glowing purple runes', '정예 주술사예요. 지팡이를 붙여요.', 1.15),
     ('고블린 대장', 'a goblin chief with crude iron armor painted on and red war paint', 'dark green skin, rusty iron, red war paint', '정예 대장이에요. 검 소품을 붙여요.', 1.25)])
fam('kobold', '코볼트 광부', 'kobold', 'humanoid', 'T',
    'A small kobold miner, a dog-faced reptilian humanoid', 'about 1.0 m tall',
    'rust-orange scaly skin, brown leather apron, dull iron helmet', 'dog-like snout, small horns, simple mining helmet, short tail, empty hands', '',
    '코볼트 왕 크랙의 지정 몬스터예요.',
    [('코볼트 대장장이', 'a kobold blacksmith with a soot-black leather apron and glowing forge burns', 'rust red scales, soot black apron, orange glow', '정예예요. 망치 소품을 붙여요.', 1.2),
     ('광맥 코볼트 감독관', 'a kobold overseer with gray-blue scales and a studded leather vest', 'gray-blue scales, dark leather, brass studs', '잿빛 광맥의 감독관이에요.', 1.05)])
fam('ratman', '창고 쥐인간', 'rat-man', 'humanoid', 'T',
    'A hunched rat-man humanoid', 'about 1.4 m tall',
    'dirty brown fur, pink tail and hands, tattered gray cloth', 'rat head with long incisors, long naked tail, hunched posture, clawed empty hands', '',
    '쥐인간 가족 기본 모델이에요.',
    [('하수 쥐인간', 'a sewer rat-man with green-black stained fur and dripping slime', 'green-black fur, sickly green slime', '하수도 쥐인간이에요.', 1.0),
     ('지하 쥐 주술사', 'a rat-man shaman with a bone necklace and glowing green runes', 'gray-brown fur, bone white, glowing green runes', '지팡이를 붙여요.', 1.0),
     ('쥐인간 주술사', 'a rat-man sorcerer with gray fur and purple robe rags', 'gray fur, faded purple cloth, yellow eyes', '지팡이를 붙여요.', 1.0)])
fam('skeleton', '해골 광부', 'skeleton', 'humanoid', 'T',
    'An undead skeleton', 'about 1.75 m tall',
    'aged ivory bones, dusty brown leather straps, faint blue eye glow', 'hollow eye sockets with blue glow, cracked skull, open ribcage, a few leather straps, empty bony hands', '',
    '해골 가족 기본 모델이에요. 광부 느낌은 흙먼지 색으로 내요.',
    [('폐허 해골', 'a moldy skeleton with green-stained bones and cobwebs', 'moldy green-gray bones, cobweb white', '폐허 마을 해골이에요.', 1.0),
     ('해골 병사', 'a skeleton soldier with rusty chainmail and a dented helmet painted on', 'ivory bones, rusty chainmail, dull silver', '묘지의 군주의 지정 몬스터예요. 검 소품을 붙여요.', 1.0),
     ('해골 궁수', 'a skeleton archer with dark leather quiver straps and a hood', 'dark ivory bones, black leather, green eye glow', '정예예요. 활을 붙여요.', 1.1),
     ('수도원 해골 기사', 'a skeleton knight with tarnished silver plate and a faded monk tabard painted on', 'tarnished silver, faded white and red tabard', '검 소품을 붙여요.', 1.05),
     ('난파 선원 해골', 'a shipwrecked sailor skeleton with barnacles, seaweed and a torn shirt', 'bleached bones, seaweed green, barnacle gray', '버려진 등대 해골이에요.', 1.0),
     ('해골 선원', 'a salt-bleached skeleton sailor with striped rags', 'white bones, faded red-and-white stripes', '난파선 해골이에요. 단검 소품을 붙여요.', 1.0),
     ('얼음 궁수 해골', 'a frost-covered skeleton archer with icicles on its bones', 'blue-white frosted bones, icy cyan glow', '활을 붙여요. 영웅 변신 예시(원거리)예요.', 1.0)])
fam('zombie', '썩은 좀비', 'zombie', 'humanoid', 'T',
    'A rotting zombie villager', 'about 1.75 m tall',
    'gray-green decaying skin, torn brown peasant clothes', 'sunken eyes, torn clothes, exposed rib patches, slumped shoulders, empty hands', '',
    '좀비·구울 가족 기본 모델이에요.',
    [('구울', 'a pale ghoul with gaunt gray skin and a bloodied mouth', 'pale gray skin, dark red stains, black nails', '망자의 묘지 구울이에요.', 1.0),
     ('저주받은 촌장', 'a cursed village elder with a faded fine coat, a chain of office and purple curse veins', 'gray skin, faded burgundy coat, gold chain, purple veins', '유령 마을의 탱커예요. 조금 크게 써요.', 1.15),
     ('익사자', 'a drowned corpse with blue-gray waterlogged skin and seaweed', 'blue-gray skin, seaweed green, wet dark cloth', '난파선의 익사자예요.', 1.0),
     ('늪 구울', 'a swamp ghoul covered in moss and mud', 'mud brown, moss green, pale yellow eyes', '저주받은 늪 구울이에요.', 1.0),
     ('잿더미 구울', 'a charred ghoul with blackened skin and glowing ember cracks', 'charcoal black, ember orange cracks', '잿더미 마을 구울이에요.', 1.0)])
fam('ghost', '떠도는 망령', 'hooded wraith', 'humanoid', 'float',
    'A floating hooded wraith ghost whose tattered robe trails into wisps instead of legs', 'about 1.8 m tall',
    'pale ghostly blue-gray, glowing cyan eyes', 'skeletal hands, torn hood, robe ends dissolving into mist, slightly translucent painted look', '',
    '망령·유령 가족 기본 모델이에요. 다리는 로브 속에 숨어 있어도 사람형 리깅이 돼요. 마법형 고급 변신 예시예요.',
    [('묘지 망령', 'a grave wraith in a dark gray burial shroud with green eyes', 'dark gray shroud, sickly green glow', '망자의 묘지 망령이에요.', 1.0),
     ('마을 망령', 'the ghost of a villager in faded peasant clothes', 'faded brown and beige, pale blue glow', '유령 마을 망령이에요.', 1.0),
     ('울부짖는 유령', 'a screaming ghost with wild white hair and a gaping mouth', 'white and pale green glow', '유령 마을의 술사예요.', 1.0),
     ('고해 망령', 'a ghostly monk in faded confessional robes', 'faded purple and gray, candle-yellow eyes', '버려진 수도원 망령이에요.', 1.0),
     ('선실 망령', 'a sea ghost in a rotten sailor coat', 'teal and dark green, glowing sea-green eyes', '난파선 망령이에요.', 1.0),
     ('등대지기 망령', 'a lighthouse keeper ghost in an oilskin coat with a yellow lantern glow', 'dark yellow oilskin, warm lantern glow', '버려진 등대 망령이에요.', 1.0),
     ('서리 망령 병사', 'a frozen soldier ghost with icy armor painted on', 'frosted steel blue, white ice', '서리 요새 망령 병사예요.', 1.0),
     ('서리 마법사 망령', 'a frost mage ghost in an icy blue robe with frost runes', 'ice blue robe, white runes', '서리 요새 마법사예요.', 1.0),
     ('불탄 마을 망령', 'a burned villager ghost with charred edges and ember glow', 'charcoal and ember orange', '잿더미 마을 망령이에요.', 1.0),
     ('불꽃 마법사 망령', 'a fire mage ghost in red-orange robes', 'crimson and orange robe, yellow flame glow', '불타는 협곡 마법사예요.', 1.0),
     ('잿빛 드워프 망령', 'a stocky dwarf miner ghost with a long braided beard painted on', 'ash gray, dull bronze, pale glow', '정예예요. 조금 작고 굵게 써요.', 0.9),
     ('고대 왕의 망령', 'the ghost of an ancient desert king with a golden crown and royal robes', 'gold, deep blue and white, amber glow', '정예·대형이라 크게 써요.', 1.6),
     ('망각의 그림자', 'a pure black shadow wraith with violet eyes', 'pure black, violet glow', '망각의 섬 그림자예요.', 1.0),
     ('거인 영혼', 'the huge pale spirit of a dead giant', 'pale blue-white glow', '대형이라 아주 크게 써요.', 2.2),
     ('유령 선장', 'a ghost ship captain with a tricorn hat and a long captain coat', 'dark navy and gold, green ghost glow', '정예·대형이라 크게 써요.', 1.5)])
fam('mummy', '사막 미라', 'mummy', 'humanoid', 'T',
    'A desert mummy', 'about 1.8 m tall',
    'yellowed linen bandages, dark dried skin, gold scarab amulet', 'hanging bandage strips, glowing amber eyes, empty hands', '',
    '미라 가족 기본 모델이에요.',
    [('유적 미라', 'a dusty mummy with gray bandages and moss', 'dusty gray bandages, moss green', '사막 유적 지하 미라예요.', 1.0),
     ('왕의 미라 병사', 'a mummy soldier with bronze scale armor and a red sash painted on', 'bronze, red sash, linen', '창 소품을 붙여요.', 1.0),
     ('미라 사제', 'a mummy priest with a purple and gold shawl', 'purple, gold, linen', '지팡이를 붙여요.', 1.0),
     ('왕실 근위 미라', 'a royal guard mummy with gold and lapis armor painted on', 'gold, lapis blue, linen', '탱커라 조금 크게 써요.', 1.1),
     ('왕실 주술 미라', 'a royal sorcerer mummy with black bandages and green runes', 'black bandages, glowing green runes, gold', '지팡이를 붙여요.', 1.0)])
fam('bandit', '산적 졸개', 'human bandit', 'humanoid', 'T',
    'A human bandit thug in worn leather', 'about 1.8 m tall',
    'worn brown leather, dark red scarf, dull iron buckles', 'face scarf mask, hood, leather bracers, belt pouches, empty hands with no weapon', '',
    '사람형 악당(15종) 기본 모델이에요. 무기는 소품을 붙여요.',
    [('산적 궁수', 'a bandit archer with a green hood and quiver straps', 'forest green hood, brown leather', '활을 붙여요.', 1.0),
     ('산적 두목 호위', 'a heavier bandit bodyguard with studded leather and painted iron pauldrons', 'dark leather, iron gray, red scarf', '탱커라 조금 크게 써요. 도끼 소품을 붙여요.', 1.1),
     ('협곡 도적', 'a canyon outlaw in a dusty ash-gray cloak with goggles painted on', 'ash gray cloak, tan leather', '잿빛 협곡 도적이에요. 단검을 붙여요.', 1.0),
     ('들판 약탈자', 'a raider in a ragged straw-colored cloak and rusty gear', 'straw yellow, rust brown', '굶주린 들판 약탈자예요. 검을 붙여요.', 1.0),
     ('약탈자 석궁수', 'a raider crossbowman in black leather', 'black leather, dark red', '석궁 소품을 붙여요. 희귀 변신 예시(원거리)예요.', 1.0),
     ('약탈자 검사', 'a raider swordsman in patched chainmail', 'patched steel gray, brown leather', '검을 붙여요.', 1.0),
     ('사막 도적', 'a desert bandit in sand-colored wraps and a turban', 'sand beige, indigo sash', '단검을 붙여요.', 1.0),
     ('고개 산적 전사', 'a mountain pass brigand in a fur-lined cloak dusted with snow', 'gray fur, dark brown leather, snow white', '도끼를 붙여요.', 1.0),
     ('지하 도둑 길드원', 'a thieves guild member in dark charcoal leather and a purple sash', 'charcoal, deep purple', '단검을 붙여요.', 1.0),
     ('도둑 길드장', 'a thieves guild master in black and gold leather with an ornate half mask painted on', 'black, gold trim, crimson', '정예라 조금 크게 써요.', 1.1),
     ('해적 선원', 'a pirate sailor with a striped shirt and a bandana', 'red-and-white stripes, navy pants', '단검을 붙여요.', 1.0),
     ('해적 석궁수', 'a pirate crossbowman in a faded blue coat', 'faded navy blue, brown leather', '석궁을 붙여요.', 1.0),
     ('해적 갑판장', 'a burly pirate boatswain in a heavy coat', 'dark brown coat, brass buttons, red sash', '정예·대형이라 크게 써요. 도끼를 붙여요.', 1.3),
     ('흡혈귀 하인', 'a pale vampire servant in a black butler coat with red eyes', 'pale gray skin, black coat, blood red eyes', '피의 숲의 하인이에요.', 1.0),
     ('그림자 암살자', 'a shadow assassin in black-violet leather with a deep hood and glowing eyes', 'black and violet, glowing violet eyes', '단검을 붙여요.', 1.0)])
fam('caster', '타락한 수도사', 'hooded robed human', 'humanoid', 'T',
    'A hooded human cultist spellcaster in long robes', 'about 1.8 m tall',
    'dirty gray-brown robe, rope belt, faded red stole', 'deep hood shading the face, long wide sleeves, prayer beads, empty hands', '',
    '로브 입은 사람형 술사 기본 모델이에요. 지팡이는 게임에서 붙여요.',
    [('약탈자 주술사', 'a raider shaman in a patchwork robe with bone charms', 'patchwork brown and green, bone white', '약탈자 요새 술사예요.', 1.0),
     ('독술사', 'a poisoner in a dark green robe with vials painted on the belt', 'dark green, glass vial colors, black', '세리아 지하 수도 술사예요.', 1.0),
     ('불꽃 술사', 'a fire cultist in a red-orange robe with ember patterns', 'crimson, orange embers, black trim', '용암 동굴 술사예요.', 1.0),
     ('어둠 마법사', 'a dark sorcerer in a black and violet robe with silver runes', 'black, violet, silver runes', '드라엔 성채 술사예요.', 1.0),
     ('용 무덤 사령술사', 'a necromancer in a bone-white and black robe with skull clasps', 'bone white, black, sickly green glow', '전설 변신 예시(마법)예요.', 1.0),
     ('망각의 현자', 'a forgotten sage in a faded indigo robe with star embroidery and a pale mask', 'faded indigo, silver stars, pale mask', '망각의 섬 술사예요.', 1.0),
     ('흑룡 숭배자', 'a black dragon cultist in a black robe with a red dragon sigil', 'black, blood red sigil', '흑룡의 둥지 술사예요.', 1.0)])
fam('witch', '바다 마녀', 'witch', 'humanoid', 'T',
    'A sinister human witch woman in a long layered dress and a hooded mantle', 'about 1.75 m tall',
    'sea teal and dark kelp green, pearl accents, pale skin', 'long dark hair, layered ragged skirt, shell and pearl jewelry, empty hands', '',
    '마녀·세이렌 가족 기본 모델이에요.',
    [('안개 세이렌', 'a mist siren with pale scales and fins painted on her arms', 'pale blue-gray, silver scales, pearl', '안개 호수 술사예요.', 1.0),
     ('해안 세이렌', 'a coastal siren with sea-green scales and coral jewelry', 'sea green, coral red, gold', '세이렌 해안 술사예요.', 1.0),
     ('숲의 마녀', 'a forest witch in moss green and black with twigs in her hair', 'moss green, black, bark brown', '대마녀 모르가의 지정 몬스터예요.', 1.0),
     ('안개 마녀', 'a mist witch in silver-gray flowing robes', 'silver gray, pale lilac', '영웅 변신 예시(마법)예요.', 1.0),
     ('저주 늪 마녀', 'a swamp hag in mud-brown rags with bone charms', 'mud brown, bone white, sickly green', '저주받은 늪 마녀예요.', 1.0),
     ('마녀 제자', 'a young witch apprentice in a purple dress', 'purple, black, silver', '조금 작게 써요.', 0.95),
     ('시녀장 마녀', 'a head witch in black and crimson with a high collar', 'black, crimson, gold', '정예라 조금 크게 써요.', 1.1)])
fam('knight', '녹슨 갑옷', 'animated plate armor', 'humanoid', 'T',
    'A suit of full plate armor animated by dark magic', 'about 1.9 m tall',
    'rusty iron, faded blue cloth tabard', 'closed great helm with a glowing eye slit, tattered cape, empty gauntlets', '',
    '갑옷 기사 가족 기본 모델이에요. 검·석궁은 소품을 붙여요.',
    [('마녀의 기사', 'a witch knight in black thorny armor with green glow', 'black steel, poison green glow', '정예라 조금 크게 써요.', 1.15),
     ('타락한 기사', 'a fallen knight in blackened steel with red glowing cracks', 'blackened steel, ember red cracks', '흑룡 드라엔의 지정 몬스터예요.', 1.05),
     ('타락한 경비병', 'a corrupted castle guard in dark iron armor', 'dark iron, dull red tabard', '창 소품을 붙여요.', 1.0),
     ('성벽 석궁수', 'a castle wall crossbowman in dark iron half plate', 'dark iron, black leather, red', '석궁을 붙여요. 전설 변신 예시(원거리)예요.', 1.0),
     ('망각의 기사', 'a ghostly knight in pale silver armor with violet glow', 'pale silver, violet glow', '망각의 섬 기사예요.', 1.1),
     ('죽음의 기사', 'a death knight in black and gold armor with skull motifs', 'black steel, gold trim, cold blue eyes', '정예라 크게 써요.', 1.2)])
fam('orc', '오크 보병', 'orc warrior', 'humanoid', 'T',
    'A muscular orc warrior', 'about 2.0 m tall',
    'olive green skin, dark leather and rusty iron armor, red war paint', 'tusks, heavy brow, topknot, one spiked shoulder pad, empty hands with no weapon', '',
    '오크 가족 기본 모델이에요.',
    [('오크 궁수', 'an orc archer in lighter leather', 'olive skin, brown leather, green cloth', '활을 붙여요.', 1.0),
     ('오크 주술사', 'an orc shaman with bone and feather ornaments', 'olive skin, bone white, feather red', '지팡이를 붙여요. 희귀 변신 예시(마법)예요.', 1.0),
     ('오크 전투대장', 'an orc war captain in heavy black iron armor', 'dark green skin, black iron, red cloth', '정예·대형이라 크게 써요. 희귀 변신 예시(근접)예요.', 1.3),
     ('오크 호위병', 'an orc escort in brown leather with a painted shield emblem', 'olive skin, brown leather', '도끼를 붙여요.', 1.0),
     ('오크 보급 주술사', 'an orc supply shaman with satchels and bone charms', 'olive skin, tan satchels, bone white', '지팡이를 붙여요.', 1.0),
     ('오크 짐꾼', 'a huge bare-chested orc porter with a rope harness', 'olive skin, rope tan', '대형이라 크게 써요.', 1.4),
     ('오크 요새 수비병', 'an orc fortress guard in heavy iron plates', 'olive skin, dark iron', '탱커예요. 도끼를 붙여요.', 1.1),
     ('오크 광전사', 'a bare-chested orc berserker covered in scars and red paint', 'olive skin, blood red paint', '도끼를 붙여요.', 1.0),
     ('오크 흑마술사', 'an orc warlock in a black robe with purple runes', 'dark green skin, black, purple glow', '지팡이를 붙여요.', 1.0),
     ('오크 근위대장', 'an orc royal guard captain in black iron with gold trim', 'dark green skin, black iron, gold', '정예·대형이라 크게 써요.', 1.35),
     ('비룡 조련사 오크', 'an orc wyvern tamer in leather made of red wyvern scales', 'olive skin, red scales, brown leather', '비룡 둥지의 오크예요.', 1.0)])
fam('orcrider', '오크 늑대 기수', 'orc riding a wolf', 'quad', 'stand',
    'An orc warrior riding a big wolf, sculpted as one combined creature with the rider seated firmly on the saddle', 'about 2.3 m tall, 2.4 m long',
    'olive green orc skin, dark leather, gray wolf fur', 'orc holding reins, wolf with saddle and bridle, rider legs merged into the saddle', '',
    '탄 채로 한 덩어리 모델이에요(네발 리깅). 오크 족장 바르크의 지정 몬스터예요.',
    [('오크 정찰 기수', 'a lightly armored orc scout riding a gray wolf', 'olive skin, light brown leather, gray fur', '늑대 기수 평원 기수예요.', 1.0),
     ('오크 창기병', 'a heavily armored orc lancer riding a brown wolf', 'dark iron armor, brown fur, red banners', '탱커예요.', 1.05)])
fam('lizardman', '호수 리자드맨', 'lizardman', 'humanoid', 'T',
    'A lizardman warrior', 'about 1.9 m tall',
    'teal-green scales, pale yellow belly, bone and leather harness', 'crocodile-like snout, tail, crest frills, clawed empty hands', '',
    '리자드맨·물고기 사람형 기본 모델이에요.',
    [('리자드맨 창병', 'a lizardman spearman with darker green scales and a leather harness', 'dark green scales, brown leather', '창 소품을 붙여요.', 1.0),
     ('리자드맨 독침수', 'a lizardman poison dart thrower with purple spotted scales', 'olive scales, purple spots', '원거리예요.', 1.0),
     ('습지 리자드맨', 'a swamp lizardman with muddy brown scales', 'mud brown, moss green', '창을 붙여요.', 1.0),
     ('리자드맨 샤먼', 'a lizardman shaman with feathered crest paint and bead necklaces', 'teal scales, red feathers, beads', '지팡이를 붙여요.', 1.0),
     ('유적 리자드맨 전사', 'a ruin lizardman warrior with bronze armor pieces painted on', 'gray-green scales, bronze', '검을 붙여요.', 1.0),
     ('늪 유적 사제', 'a lizardman priest with gold and jade ornaments', 'dark teal scales, gold, jade', '지팡이를 붙여요.', 1.0),
     ('신전 머맨 병사', 'a fish-man soldier with blue fish scales and fin patterns', 'deep blue scales, silver fins', '창을 붙여요.', 1.0),
     ('심해 사제', 'a deep-sea fish-man priest with bioluminescent spots', 'abyss navy, glowing cyan spots', '지팡이를 붙여요.', 1.0),
     ('소라 기사', 'a conch knight with spiral shell armor painted over its scales', 'shell pink and cream, sea blue', '세이렌 해안 탱커예요.', 1.1)])
fam('dragonkin', '용인족 전사', 'dragonkin', 'humanoid', 'T',
    'A dragonkin warrior, a tall humanoid dragon-man with small wings folded on its back', 'about 2.2 m tall',
    'dark crimson scales, black horns, bronze armor plates', 'horned dragon head, folded wings, long tail, clawed empty hands', '',
    '용인족 기본 모델이에요.',
    [('용인족 주술사', 'a dragonkin sorcerer with robes painted over crimson scales', 'crimson scales, dark robe, gold', '조금 작게 써요. 지팡이를 붙여요.', 0.9),
     ('흑룡 용인족 근위병', 'a black-scaled dragonkin guard in heavy dark armor', 'black scales, dark iron, red eyes', '탱커예요.', 1.05),
     ('흑룡 친위대장', 'a black dragonkin elite captain in obsidian and gold armor', 'black scales, obsidian, gold', '정예라 크게 써요.', 1.2)])
fam('troll', '바위 트롤', 'troll', 'humanoid', 'T',
    'A hulking rock troll', 'about 2.6 m tall',
    'gray-brown stony skin, moss patches, dark loincloth', 'very long arms, hunched back, small head, huge hands', '',
    '트롤 가족 기본 모델이에요. 고급 변신 예시(근접)예요.',
    [('어린 강 트롤', 'a young river troll with blue-green wet skin', 'blue-green skin, river weed', '조금 작게 써요.', 0.8),
     ('얼음 트롤', 'an ice troll with pale blue skin and frost', 'pale blue skin, white frost', '얼어붙은 산맥 트롤이에요.', 1.05),
     ('빙하 트롤 족장', 'a glacier troll chieftain with icy blue skin and a bone crown painted on', 'icy blue, bone white', '정예라 크게 써요.', 1.3)])
fam('giant', '언덕 거인', 'giant', 'humanoid', 'T',
    'A hill giant', 'about 4 m tall',
    'tan weathered skin, crude hide loincloth, rope belt', 'bald head, heavy jaw, big belly, bare feet, empty hands', '',
    '거인·오우거 가족 기본 모델이에요.',
    [('돌팔매 거인', 'a slinger giant with a leather sling bag painted on', 'ruddy skin, brown leather', '돌 던지기는 게임 효과로 넣어요.', 0.95),
     ('고원 오우거', 'a highland ogre with gray-green skin and fur scraps', 'gray-green skin, brown fur', '조금 작게 써요.', 0.8),
     ('안개 거인', 'a mist giant with pale blue-gray skin', 'pale blue-gray, white mist', '안개 계곡 거인이에요.', 1.0),
     ('얼음 거인 전사', 'a frost giant warrior with icy blue skin and steel bracers', 'icy blue skin, steel, white beard', '정예예요.', 1.1),
     ('얼음 오우거', 'an ice ogre with white fur scraps and frost', 'pale skin, white fur', '조금 작게 써요.', 0.85),
     ('얼어붙은 거인 시체', 'a frozen giant corpse covered in ice', 'blue-gray dead skin, ice', '거인 묘지 탱커예요.', 1.0),
     ('늪 망자 거인', 'an undead swamp giant with rotting skin and moss', 'rotting green-gray, moss', '저주받은 늪 탱커예요.', 1.0),
     ('불꽃 거인', 'a fire giant with charcoal skin, lava cracks and burning hair', 'charcoal, lava orange, fire', '전설 변신 예시(근접)예요.', 1.1)])
fam('yeti', '설인', 'yeti', 'humanoid', 'T',
    'A yeti, an ape-like snow beast standing upright', 'about 2.4 m tall',
    'shaggy white fur, gray face and hands, pale blue eyes', 'long arms, broad shoulders, small horns, heavy brow', '',
    '설인 가족 기본 모델이에요.',
    [('어린 설인', 'a young yeti with fluffy cream fur', 'cream white, light gray', '작게 써요.', 0.7),
     ('설인 주술사', 'a yeti shaman with blue tribal paint and bone beads', 'white fur, blue paint, bone', '지팡이를 붙여요.', 0.95),
     ('설인 전사', 'a yeti warrior with scarred gray fur and ice-blue war paint', 'gray-white fur, ice blue paint', '영웅 변신 예시(근접)예요.', 1.15),
     ('섬 원숭이', 'a brown island monkey with a tan face', 'brown fur, tan face', '설인 몸을 원숭이 색으로 칠해 아주 작게 써요.', 0.45)])
fam('golem', '돌 정령', 'stone golem', 'humanoid', 'T',
    'A stone golem made of stacked boulders in a humanoid shape', 'about 2.6 m tall',
    'gray granite, moss in the cracks, glowing blue rune core', 'boulder fists, thick legs, small head stone, glowing runes on the chest', '',
    '골렘 가족 기본 모델이에요.',
    [('창고 파수꾼', 'an iron-plated warehouse sentinel golem with rivets', 'riveted iron, rust, yellow eye glow', '정예예요.', 1.1),
     ('광맥 골렘', 'an ore golem with veins of metal ore', 'dark gray stone, copper and iron veins', '잿빛 광맥 탱커예요.', 1.0),
     ('이끼 골렘', 'a moss golem overgrown with green moss and ferns', 'moss green, wet gray stone', '늪지 유적 탱커예요.', 1.0),
     ('붉은 모래 골렘', 'a red sandstone golem with carved desert glyphs', 'red sandstone, gold glyphs', '정예예요.', 1.15),
     ('수정 골렘', 'a crystal golem with translucent blue crystal shards', 'pale blue crystal, white glow', '수정 들판 탱커예요.', 1.0),
     ('수정 왕 골렘', 'a crystal king golem with violet crystal crown shards', 'violet and blue crystal, bright glow', '정예라 크게 써요.', 1.3),
     ('유적 골렘', 'an ancient ruin golem of carved sandstone blocks', 'pale sandstone, faded paint', '사막 유적 탱커예요.', 1.0),
     ('유적 수호자', 'an ancient guardian golem with gold inlays and a glowing eye', 'sandstone, gold, turquoise glow', '정예예요.', 1.2),
     ('화염 골렘', 'a fire golem of black rock with molten cracks', 'black rock, molten orange', '용암 동굴 탱커예요.', 1.05),
     ('불의 수호자', 'a fire guardian golem with obsidian armor plates and a burning core', 'obsidian, bright fire core', '정예라 크게 써요.', 1.3),
     ('용 뼈 골렘', 'a golem built from huge dragon bones', 'bone white, dark sinew, green glow', '용의 무덤 탱커예요.', 1.1)])
fam('elemental', '재 정령', 'floating elemental spirit', 'none', 'float',
    'A small floating elemental spirit: a swirling core of ash and embers with a vaguely humanoid upper body and no legs', 'about 1.3 m tall',
    'ash gray, ember orange core', 'glowing core in the chest, arms made of swirling particles, tapered bottom instead of legs', '',
    '정령·요정 가족 기본 모델이에요. 리깅 없이 써도 돼요.',
    [('안개 정령', 'a mist spirit of pale blue fog', 'pale blue-white, soft cyan glow', '안개 호수 술사예요.', 1.0),
     ('불꽃 정령', 'a fire spirit of bright flames', 'orange, yellow, red', '붉은 사막 술사예요.', 1.0),
     ('서리 정령', 'a frost spirit of ice shards', 'ice blue, white', '얼어붙은 산맥 술사예요.', 1.0),
     ('바람 정령', 'a wind spirit of swirling pale green air', 'pale mint green, white', '운무 고원 술사예요.', 1.0),
     ('폭풍 정령', 'a sandstorm spirit of whirling sand and lightning', 'sand yellow, electric blue', '모래 폭풍 평원 술사예요.', 1.0),
     ('수정 수호 정령', 'a crystal guardian spirit of faceted blue crystal', 'blue crystal, white glow', '수정 들판 술사예요.', 1.0),
     ('수정 정령', 'a violet crystal spirit', 'violet crystal, pink glow', '수정 동굴 술사예요.', 1.0),
     ('소금 정령', 'a salt spirit of white salt crystals', 'white, pale pink', '소금 호수 술사예요.', 1.0),
     ('빙결 정령', 'a deep-freeze spirit of dark blue ice', 'deep blue ice, white frost', '빙하 동굴 술사예요.', 1.0),
     ('화산 정령', 'a volcano spirit of black rock and lava', 'black rock, lava orange', '화산 분화구 술사예요.', 1.0),
     ('용암 정령', 'a lava spirit of molten rock', 'molten red-orange, dark crust', '용암 강 술사예요.', 1.0),
     ('가시 정령', 'a thorn spirit of black thorny vines', 'black-green thorns, red glow', '검은 가시밭 술사예요.', 1.0),
     ('물 요정', 'a small water fairy spirit with translucent water wings', 'clear aqua blue, white', '작게 써요.', 0.7),
     ('얼음 요정', 'a small ice fairy spirit with frosty wings', 'ice white, pale blue', '작게 써요.', 0.7),
     ('거북 등 정령', 'an island spirit of moss, shell and seawater', 'moss green, shell brown, aqua', '거북 섬 술사예요.', 1.0)])
fam('treant', '나무 정령', 'treant', 'humanoid', 'T',
    'A treant, a walking tree creature', 'about 3 m tall',
    'dark bark brown, moss green, amber glowing eyes', 'branch arms with twig fingers, root feet, leafy crown, knotted face', '',
    '나무 가족 기본 모델이에요.',
    [('저주받은 나무', 'a cursed dead tree with black bark and purple glow', 'black bark, purple glow', '마녀의 숲 탱커예요.', 1.05),
     ('잠긴 나무 정령', 'a sunken waterlogged tree spirit with algae', 'wet dark brown, algae green', '수몰된 숲 탱커예요.', 1.0),
     ('피의 나무', 'a blood tree with red bark and crimson leaves', 'dark red bark, crimson leaves', '피의 숲 탱커예요.', 1.05),
     ('가시 덩굴', 'a mass of black thorn vines shaped like a tree', 'black-green thorns, red buds', '검은 가시밭 탱커예요.', 1.0)])
fam('spider', '숲 거미', 'giant spider', 'other', 'stand',
    'A giant forest spider', 'body about 1.2 m across including legs',
    'dark brown and black hairy body, gray markings, red eyes', 'eight long jointed legs, fangs, bulbous abdomen with pattern', '',
    '거미 가족 기본 모델이에요(거미 골격).',
    [('새끼 독거미', 'a small venomous spider with green markings', 'black, poison green markings', '작게 써요.', 0.6),
     ('거미 사냥꾼', 'a hunting spider with striped legs', 'brown and tan stripes', '거미 숲 거미예요.', 1.0),
     ('여왕거미 근위병', 'a large armored spider guard with dark purple plating', 'dark purple, black, red eyes', '대형이라 크게 써요.', 2.0),
     ('수정 거미', 'a crystal spider with blue crystal growths', 'dark gray, blue crystals', '잿빛 광맥 거미예요.', 1.1),
     ('낙타 거미', 'a large hairy desert camel spider', 'sandy tan, pale hair', '대형이라 크게 써요.', 1.6)])
fam('scorpion', '사막 전갈', 'giant scorpion', 'other', 'stand',
    'A giant desert scorpion', 'about 1.6 m long',
    'red-brown chitin, dark claws, amber stinger', 'big pincers, segmented tail with a raised stinger, eight legs', '',
    '전갈·벌레 가족 기본 모델이에요.',
    [('협곡 전갈 떼', 'a small canyon scorpion', 'dusty orange, black tips', '작게 써요(떼로 나와요).', 0.6),
     ('독침 전갈', 'a venom scorpion with a purple glowing stinger', 'dark brown, purple venom', '전갈 협곡 전갈이에요.', 1.0),
     ('황제 전갈', 'an emperor scorpion with black armored chitin and gold edges', 'glossy black, gold edges', '대형이라 크게 써요.', 2.2),
     ('무덤 전갈', 'a tomb scorpion with pale bone-colored chitin', 'bone white, gray', '왕의 무덤 전갈이에요.', 1.0),
     ('함정 스카라브', 'a scarab beetle with iridescent green shell', 'iridescent green and gold', '전갈 몸을 딱정벌레처럼 칠해요.', 0.7),
     ('불개미 병정', 'a giant fire ant soldier', 'red-orange chitin, black', '전갈 몸을 개미처럼 칠해요.', 0.9)])
fam('crab', '모래 게', 'crab', 'other', 'stand',
    'A sand crab monster', 'about 0.6 m across',
    'sandy orange shell, pale claws', 'two big claws, stalk eyes, six walking legs', '',
    '게 가족 기본 모델이에요.',
    [('갈고리 게', 'a huge hook-clawed crab with barnacles', 'dark red shell, barnacle gray', '대형이라 아주 크게 써요.', 2.5),
     ('소금 게', 'a salt-crusted white crab', 'white salt crust, pale pink', '소금 호수 게예요.', 1.2)])
fam('bat', '광산 박쥐', 'giant bat', 'other', 'float',
    'A giant cave bat with wings spread', 'wingspan about 1.2 m',
    'dark gray-brown fur, leathery black wings, red eyes', 'big ears, fangs, clawed wings', '',
    '박쥐·나방 가족 기본 모델이에요.',
    [('포자 박쥐', 'a spore bat with mushroom growths on its fur', 'brown fur, mushroom yellow spots', '버섯 골짜기 박쥐예요.', 1.0),
     ('수정 박쥐', 'a crystal bat with crystal shards on its wings', 'dark violet, blue crystal', '수정 동굴 박쥐예요.', 1.0),
     ('빙하 박쥐', 'an ice bat with frosted white fur', 'white, icy blue', '빙하 동굴 박쥐예요.', 1.0),
     ('수정 나방', 'a crystal moth with shimmering pale wings', 'pale lilac, glittering white', '박쥐 몸을 나방처럼 칠해요.', 1.0)])
fam('bird', '들판 까마귀', 'large crow', 'other', 'stand',
    'A large monstrous crow', 'about 0.6 m tall standing, wings folded',
    'glossy black feathers, gray beak, red eyes', 'ragged feathers, sharp beak, strong talons', '',
    '새 가족 기본 모델이에요(새 골격).',
    [('갈매기', 'a gull with white and gray feathers', 'white, light gray, yellow beak', '해안 모래밭 새예요.', 1.0),
     ('시체 까마귀', 'a corpse crow with tattered black feathers and exposed bone', 'black, bone white, green eyes', '망자의 묘지 새예요.', 1.1),
     ('마녀의 까마귀', 'a witch raven with purple-sheen feathers and glowing eyes', 'black with purple sheen', '마녀의 숲 새예요.', 1.1),
     ('묘지 까마귀 떼', 'a gray graveyard crow', 'dark gray, frost white', '떼로 나와요.', 0.9),
     ('절벽 독수리', 'a cliff eagle with brown feathers and a white head', 'brown, white head, yellow beak', '크게 써요.', 1.5),
     ('호수 독수리', 'a lake eagle with gray-blue feathers', 'gray-blue, white', '크게 써요.', 1.5),
     ('갈대 학', 'a reed crane with white and black feathers and a red crown', 'white, black, red crown', '크게 써요.', 1.6)])
fam('harpy', '협곡 하피', 'harpy', 'humanoid', 'T',
    'A harpy, a bird-woman with feathered wings instead of arms and taloned bird legs', 'about 1.6 m tall',
    'ash brown feathers, pale gray skin, yellow eyes', 'wing-arms held straight out to the sides, wild hair, talons', '',
    '하피 가족 기본 모델이에요. 고급 변신 예시(원거리)예요.',
    [('둥지 지킴이 하피', 'a nest guardian harpy with darker brown feathers and bone trinkets', 'dark brown, bone white', '독수리 절벽 하피예요.', 1.05),
     ('북풍 하피', 'a north wind harpy with white and gray feathers', 'white, slate gray, ice blue', '북풍 고개 하피예요.', 1.0),
     ('화염 하피', 'a fire harpy with red and orange feathers', 'red, orange, ember', '불타는 협곡 하피예요.', 1.0)])
fam('drake', '어린 비룡', 'young wyvern', 'other', 'stand',
    'A young wyvern drake with two legs, bat-like wings and a long tail', 'body about 3 m long, wings folded',
    'dark red scales, bronze belly, black horns', 'two strong legs, wing-arms folded, horned head, spiked tail', '',
    '비룡 가족 기본 모델이에요(날개 달린 짐승 골격).',
    [('화염 비룡 새끼', 'a young fire drake with glowing orange scales', 'orange-red scales, yellow glow', '용암 동굴 비룡이에요.', 1.0),
     ('둥지 지킴이 비룡', 'an adult nest guardian wyvern with dark scales and scars', 'dark brown-red scales, scars', '크게 써요.', 1.6),
     ('화염 와이번', 'a fire wyvern with burning red scales', 'crimson, fire orange', '크게 써요.', 1.3),
     ('해골 와이번', 'a skeletal undead wyvern with torn wing membranes', 'bone white, dark membrane, green glow', '크게 써요.', 1.3),
     ('흑룡 새끼', 'a black dragon whelp with obsidian scales and red eyes', 'obsidian black, red eyes', '흑룡의 둥지 비룡이에요.', 1.2),
     ('심장 수호 용', 'a guardian dragon with crimson scales and gold horns', 'crimson, gold horns, ember glow', '정예라 아주 크게 써요.', 2.0),
     ('구름 그리핀', 'a cloud griffin with white feathers painted over the body and a golden beak', 'white feathers, gold, sky blue', '비룡 몸을 그리핀처럼 칠해요. 모양이 아쉬우면 따로 만들어도 돼요.', 1.2)])
fam('hydra', '어린 히드라', 'young hydra', 'other', 'stand',
    'A young three-headed hydra', 'body about 3.5 m long, heads about 2.5 m high',
    'swamp green scales, yellow belly, black spines', 'three serpent heads on long necks, four squat legs, thick tail', '',
    '머리가 셋이라 따로 만들어요.', [])
fam('naga', '신전 수호 나가', 'naga', 'other', 'stand',
    'A naga temple guardian: humanoid upper body with a long serpent tail instead of legs', 'about 2.4 m tall, tail 4 m long',
    'deep teal scales, gold temple armor, pearl', 'serpent tail coiled behind, four arms crossed, crown-like crest', '',
    '하반신이 뱀이라 따로 만들어요.', [])
fam('lizard', '갈대 도마뱀', 'large lizard', 'quad', 'stand',
    'A large swamp lizard', 'about 1.8 m long including tail',
    'olive green scales, pale belly, yellow eyes', 'low sprawling legs, long tail, spiny back ridge', '',
    '도마뱀·악어 가족 기본 모델이에요.',
    [('용암 도마뱀', 'a lava lizard with black scales and glowing cracks', 'black, glowing orange', '용암 동굴 도마뱀이에요.', 1.0),
     ('분화구 도마뱀', 'a crater lizard with ash-gray scales', 'ash gray, red spots', '화산 분화구 도마뱀이에요.', 1.0),
     ('사막 거인 도마뱀', 'a giant desert monitor lizard', 'sand tan, brown bands', '대형이라 크게 써요.', 2.0),
     ('숲 악어', 'a forest crocodile with dark green armored scales', 'dark green, moss', '크게 써요.', 1.8),
     ('수로의 거대 악어', 'a giant sewer crocodile with pale scarred scales', 'pale gray-green, scars', '정예라 아주 크게 써요.', 2.5),
     ('오아시스 악어', 'an oasis crocodile with sandy scales', 'sand olive, tan', '크게 써요.', 1.8),
     ('하수 악어', 'a sewer crocodile with dirty slime-stained scales', 'dirty gray-green, slime', '크게 써요.', 1.8)])
fam('gargoyle', '성채 가고일', 'gargoyle', 'humanoid', 'T',
    'A stone gargoyle with bat wings and horns', 'about 2.2 m tall',
    'dark gray stone, cracked, red glowing eyes', 'horned demon face, folded stone wings, claws, tail', '',
    '가고일 가족 기본 모델이에요.',
    [('탑 가고일', 'a tower gargoyle of black stone with purple runes', 'black stone, purple runes', '마녀의 탑 가고일이에요.', 1.0),
     ('성벽 가고일', 'a wall gargoyle of weathered sandstone', 'weathered tan stone, moss', '성채 외성벽 가고일이에요.', 1.0)])
fam('slime', '산성 슬라임', 'slime', 'none', 'stand',
    'A blob slime monster', 'about 0.8 m tall',
    'translucent acid green, darker core', 'wobbly dome body, bubbles inside, simple glowing eyes', '',
    '슬라임 기본 모델이에요. 리깅 없이 써요.',
    [('마그마 슬라임', 'a magma slime of molten rock', 'molten orange, black crust', '화산 분화구 슬라임이에요.', 1.0),
     ('신전 해파리', 'a temple jellyfish with glowing blue bell', 'glowing translucent blue', '슬라임 몸을 해파리처럼 칠해요.', 1.0)])
fam('mushroom', '독버섯 인간', 'mushroom man', 'humanoid', 'T',
    'A mushroom man: a small humanoid with a big toadstool cap', 'about 1.2 m tall',
    'red cap with white spots, pale beige stalk body', 'giant mushroom cap head, spore puffs, stubby limbs, empty hands', '',
    '일반 변신 예시(마법)예요.',
    [('버섯 거인', 'a giant mushroom brute with a purple cap and moss', 'purple cap, gray-beige body, moss', '대형이라 크게 써요.', 2.2)])
fam('turtle', '성난 바다거북', 'sea turtle', 'quad', 'stand',
    'An angry sea turtle monster', 'about 1.2 m long',
    'green-brown shell, teal skin, barnacles', 'thick domed shell, beak, flipper legs', '',
    '거북 가족 기본 모델이에요.',
    [('거대 바다거북', 'a giant ancient sea turtle with a mossy shell', 'dark green shell, moss, seaweed', '대형이라 아주 크게 써요.', 2.5),
     ('수정 거북', 'a crystal turtle with blue crystals on its shell', 'gray stone, blue crystal', '수정 동굴 거북이에요.', 2.0)])
fam('scarecrow', '허수아비 골렘', 'scarecrow', 'humanoid', 'T',
    'A living scarecrow golem', 'about 1.6 m tall',
    'faded burlap brown, straw yellow, dark patches', 'stitched sack head with button eyes, straw poking out, patched coat, empty hands', '',
    '허수아비·저주 인형 기본 모델이에요.',
    [('저주 인형', 'a cursed stitched doll with button eyes and pins', 'faded purple, pale cloth, red stitches', '작게 써요.', 0.6)])
fam('sphinx', '스핑크스 석상', 'sphinx statue', 'quad', 'stand',
    'A living sphinx statue: a stone lion body with a human head wearing a royal headdress', 'about 2.5 m long',
    'pale sandstone, faded blue and gold paint', 'lion body standing, carved headdress, cracked stone', '',
    '하나뿐이라 따로 만들어요.', [])
fam('werewolf', '늑대인간 정찰병', 'werewolf', 'humanoid', 'T',
    'A werewolf scout standing upright', 'about 2.2 m tall',
    'dark gray fur, leather scout harness, yellow eyes', 'wolf head, clawed hands, digitigrade legs, ragged cloak scrap', '',
    '정예예요. 회색 숲 3장에서 나와요.', [])

# ------------------------------------------------------------- props (weapons)
PROPS = [
 ('한손검', 'a plain one-handed steel sword, straight blade, simple cross guard, leather grip', 'about 0.9 m long', '기사(남·여)와 해골 병사·약탈자 검사 등이 써요.'),
 ('기사 방패', 'a round-top heater shield, steel rim, deep blue face with a silver oath emblem (an original simple star-and-sword sigil)', 'about 0.7 m tall', '기사가 왼팔에 들어요.'),
 ('거친 몽둥이', 'a crude wooden club with iron nails', 'about 0.8 m long', '고블린·트롤·거인이 써요.'),
 ('녹슨 도끼', 'a rusty one-handed battle axe', 'about 0.8 m long', '산적·오크가 써요.'),
 ('창', 'a simple spear with a leaf-shaped iron head', 'about 2 m long', '리자드맨·미라 병사·경비병이 써요.'),
 ('석궁', 'a heavy wooden crossbow with an iron prod', 'about 0.7 m long', '석궁수들이 써요.'),
 ('단검', 'a curved dagger with a dark leather grip', 'about 0.35 m long', '도적·암살자가 써요.'),
 ('대장장이 망치', 'a heavy smithing hammer', 'about 0.6 m long', '코볼트 대장장이와 마을 대장장이가 써요.'),
]

# ------------------------------------------------------------- characters
CH = [
 ('knight_m', '기사 (남)', 'A young male human squire-knight of a fallen silver-oath order',
  'about 1.8 m tall', 'polished silver plate armor over deep blue padded cloth, small silver oath emblem on the chest, brown leather belts',
  'short dark hair, determined face, practical plate (pauldrons, breastplate, greaves), short blue cape, empty hands (sword and shield are separate props)',
  '지금 rpg/kn 시트가 있어요. 새로 만들면 교체해요. 검·방패는 소품에서 따로 만들어요.'),
 ('knight_f', '기사 (여)', 'A young female human squire-knight of a fallen silver-oath order',
  'about 1.75 m tall', 'polished silver plate armor over deep blue padded cloth, small silver oath emblem on the chest, brown leather belts',
  'tied-back hair, determined face, practical full plate (not revealing), short blue cape, empty hands (sword and shield are separate props)',
  '새로 추가예요. 설계서 클래스 표에는 기사가 남자만 있어서, 쓸지 먼저 정해 주세요.'),
 ('archer_m', '궁수 (남)', 'A young male human forest-warden ranger from a gray forest tribe',
  'about 1.8 m tall', 'forest green and moss gray leather, brown hood, bone and feather charms',
  'hooded cloak, leather bracers, quiver strap on the back with no bow in hand, light boots, empty hands (the bow is attached in game)',
  '지금 임시 모델(Quaternius 조합)을 교체해요. 활은 게임에서 손에 붙여요.'),
 ('archer_f', '궁수 (여)', 'A young female human forest-warden ranger from a gray forest tribe',
  'about 1.7 m tall', 'forest green and moss gray leather, brown hood, bone and feather charms',
  'braided hair, hooded short cloak, leather bracers, quiver strap on the back, practical outfit (not revealing), empty hands (the bow is attached in game)',
  '지금 임시 모델을 교체해요. 활은 게임에서 손에 붙여요.'),
 ('mage_m', '마법사 (남)', 'A young male human apprentice mage of a misty lake tower',
  'about 1.8 m tall', 'misty blue and silver-gray robes, pale cream undershirt, dark leather belt with scroll cases',
  'layered long robe with high collar, open sleeves, small crystal pendant, short messy hair, empty hands (the staff is attached in game)',
  '지금 임시 모델을 교체해요. 지팡이는 게임에서 손에 붙여요.'),
 ('mage_f', '마법사 (여)', 'A young female human apprentice mage of a misty lake tower',
  'about 1.7 m tall', 'misty blue and silver-gray robes, pale cream undershirt, dark leather belt with scroll cases',
  'layered long robe with high collar, open sleeves, small crystal pendant, long hair tied low, empty hands (the staff is attached in game)',
  '지금 임시 모델을 교체해요. 지팡이는 게임에서 손에 붙여요.'),
]

# ------------------------------------------------------------- NPCs
# (id, name, where, P, subject, palette, features, note, base_id or None, variant desc/pal)
NPC_BASE = [
 ('npc_guard', '마을 경비병 (롤프)', '용사의 마을 입구', 1, 'A sturdy middle-aged human village guard',
  'dull steel helmet and chain shirt, faded red tabard, brown leather', 'short beard, nasal helmet, round face, belt with horn, empty hands (spear is a separate prop)',
  '마을을 지켜라 퀘스트를 줘요. 창은 소품을 붙여요.'),
 ('npc_merchant', '마을 상인', '용사의 마을', 1, 'A cheerful plump human village merchant',
  'warm brown vest, cream shirt, green apron, brass buttons', 'round belly, mustache, coin pouch and small scales on the belt, rolled sleeves, empty hands',
  '물약·화살을 팔고 스킬북을 사요.'),
 ('npc_trainer', '훈련 교관 (하겐)', '마을 훈련장', 1, 'A grizzled older human drill instructor, a former knight lieutenant',
  'worn silver half plate, faded deep blue cloth, dark leather', 'gray crew cut, scar across one eye, broad shoulders, faded silver-oath emblem, empty hands',
  '기사의 첫 스승이에요. 옛 은빛 서약 기사단 부관이에요.'),
 ('npc_edric', '사냥꾼 에드릭', '남쪽 길 끝 야영지', 1, 'A weathered human hunter in his forties',
  'forest green and brown leather, wolf-fur collar, dark hood', 'stubble beard, hood down, quiver on back, trophy fangs on a cord, skinning knife sheathed, empty hands',
  '1~3장 사냥 퀘스트를 줘요. 궁수의 첫 스승이에요.'),
 ('npc_elder', '장로 볼든', '용사의 마을', 2, 'An old human village elder',
  'undyed wool robe, deep green shawl, wooden beads', 'long white beard, bald head, kind eyes, slightly hunched, wooden prayer beads, empty hands',
  '메인 퀘스트를 줘요. 지금 마을엔 아직 없어요.'),
 ('npc_smith', '대장장이', '각 마을', 2, 'A muscular human village blacksmith',
  'soot-stained leather apron, rolled gray shirt, iron bracers', 'bald head, thick arms, singed beard, tongs on the belt, empty hands (hammer is a separate prop)',
  '무기·판금 제작을 맡아요.'),
 ('npc_teleport', '순간이동 안내인', '각 마을', 2, 'A calm human woman teleport keeper',
  'deep indigo and silver robes, pale blue glowing trim', 'hair in a tidy bun, rune circlet, long sleeves, small crystal at the belt, empty hands',
  '마을 사이 이동을 맡아요.'),
 ('npc_irene', '숲지기 족장 아이린', '회색 숲', 3, 'A middle-aged human forest-keeper chieftain woman',
  'moss green and bark brown leather, gray wolf-fur mantle, bone ornaments', 'long gray-streaked braid, tattooed cheek marks, antler-and-bone circlet, empty hands',
  '3장과 12장의 열쇠예요. 모르가의 언니예요.'),
 ('npc_seria', '탑주 세리아', '물안개 탑', 3, 'A wise elderly human archmage woman, master of a misty lake tower',
  'misty white and pale blue robes with silver embroidery', 'silver hair, tall collar, crystal circlet, calm face, empty hands (staff attached in game)',
  '마법사의 편지 스승이에요.'),
 ('npc_kael', '부탑주 카엘', '물안개 탑 → 성채', 3, 'A sly middle-aged human mage, a deputy tower master secretly serving a dark cult',
  'pale blue tower robes with a hidden black-and-red lining, silver clasps', 'slicked-back dark hair, thin face, narrow eyes, hidden cult sigil on the inner collar, empty hands (staff attached in game)',
  '11장에서 직접 싸워요. 그래서 공격 동작도 있으면 좋아요.'),
]
NPC_VAR = [
 ('npc_wander', '떠돌이 상인', '잿빛 협곡 야영지', 2, 'npc_merchant', 'a traveling peddler with dusty travel clothes and a big backpack painted on', 'dusty tan, faded red scarf, leather', '신속 물약을 팔아요.'),
 ('npc_storage', '창고지기', '각 마을', 2, 'npc_merchant', 'a stern warehouse keeper with a gray vest and a ring of keys', 'gray vest, dark blue shirt, brass keys', '설계서에 직접 나오진 않지만 창고 보관이 있어서 넣었어요.'),
 ('npc_map', '지도 제작자', '각 마을', 2, 'npc_merchant', 'a mapmaker with ink-stained sleeves and rolled maps on the belt', 'parchment beige, ink blue, brown leather', '마법 나침반을 만들어 줘요.'),
 ('npc_jeweler', '세공사', '각 마을', 2, 'npc_merchant', 'a jeweler with a fine purple vest and a magnifying loupe', 'deep purple, gold, white', '장신구 제작을 맡아요.'),
 ('npc_leather', '가죽공', '각 마을', 2, 'npc_smith', 'a leatherworker with a tan leather apron and hide scraps', 'tan leather, olive shirt', '가죽·벨트 제작을 맡아요.'),
 ('npc_tailor', '재봉사', '각 마을', 2, 'npc_teleport', 'a seamstress with a measuring tape and colorful cloth sashes', 'cream, rose, teal cloth', '로브·망토 제작을 맡아요.'),
 ('npc_spirit', '정령 사제', '각 마을', 2, 'npc_elder', 'a spirit priest with four-colored elemental embroidery', 'white robe, green, brown, blue and orange embroidery', '궁수 Lv30 정령 속성을 정해 줘요.'),
]

# ------------------------------------------------------------- bosses
BOSS = [
 ('boss_fang', '잿빛 송곳니', 'Lv25 · 잿빛 협곡 (지금은 바람결 초원 동쪽 굴)', 1, 'quad', 'stand',
  'A massive alpha wolf boss with a jagged black crystal shard embedded in its chest',
  'body about 3 m long, 1.6 m tall at the shoulder (a 1.8 m human for reference)',
  'ash gray and soot black fur, glowing red crystal veins', 'scarred muzzle, huge fangs, torn ear, thick mane with bone trinkets, black crystal veins spreading from the chest',
  '지금 빌드에 들어 있는 보스라 P1이에요. 늑대 소환 패턴이 있어요.'),
 ('boss_toad', '늪의 왕 두꺼비', 'Lv10 · 갈대 늪지', 4, 'quad', 'stand',
  'An enormous king toad boss with a crude crown of swamp reeds and a black crystal glowing in its forehead',
  'about 2.5 m tall sitting, 3.5 m long',
  'dark swamp green, sickly yellow warts, purple poison', 'bloated throat sac, reed crown, black crystal on the forehead, dripping poison glands',
  '2장 보스예요.'),
 ('boss_krak', '코볼트 왕 크랙', 'Lv20 · 버려진 광산', 4, 'humanoid', 'T',
  'A kobold king boss, a big stocky dog-faced reptilian humanoid with a crude iron crown',
  'about 2.2 m tall', 'rust red scales, black iron, glowing red crystal studs',
  'crude iron crown, fur mantle, heavy war hammer of black-crystal-studded iron held in the right hand',
  '4장 보스예요. 망치는 모델에 붙여도 돼요(보스 전용).'),
 ('boss_lord', '묘지의 군주 (기사단장 아르만)', 'Lv30 · 망자의 묘지', 4, 'humanoid', 'T',
  'An undead former knight-commander: a towering skeletal knight in tarnished silver plate armor',
  'about 2.4 m tall', 'tarnished silver, faded deep blue, pale blue soul glow',
  'open crowned helm showing a skull with glowing blue eyes, faded silver-oath emblem, tattered blue cape, long sword in the right hand',
  '6장 보스이자 기사단장 아르만이에요. 14장의 영혼도 이 모델에 푸른 반투명 텍스처를 입혀 써요.'),
 ('boss_bark', '오크 족장 바르크', 'Lv40 · 오크 전초기지', 4, 'humanoid', 'T',
  'A massive orc chieftain boss', 'about 3 m tall', 'gray-green skin, bone white, black iron, red war paint',
  'wolf pelt cloak, bone trophies, black iron armor, huge two-handed great axe held in the right hand',
  '8장 보스예요.'),
 ('boss_queen', '붉은 모래 여왕', 'Lv50 · 붉은 사막', 4, 'humanoid', 'T',
  'An undead desert queen boss: a tall regal mummy queen', 'about 2.6 m tall', 'crimson, gold, dark linen, amber eyes',
  'tall gold crown headdress, crimson and gold robes, bandaged arms, floating sand swirling at the feet',
  '10장 보스예요. 신화 변신 예시(원거리)예요.'),
 ('boss_morga', '대마녀 모르가', 'Lv60 · 마녀의 숲', 4, 'humanoid', 'T',
  'A corrupted archwitch boss, a tall human forest-keeper woman', 'about 2.2 m tall', 'black and moss green, glowing poison green eyes, bark brown',
  'crown of twisted antler-like branches, layered black and moss-green robes, thorn vines wrapped around the arms, long dark hair',
  '12장 보스이자 잿빛 서약단 수장이에요. 신화 변신 예시(마법)예요.'),
 ('boss_draen', '흑룡 드라엔', 'Lv70 · 드라엔 성채 폐허 (길드 레이드)', 4, 'other', 'stand',
  'A colossal black dragon boss with four legs and two huge bat wings',
  'body about 14 m long (a 1.8 m human for reference)', 'obsidian black scales, molten red cracks, gold-gray horns',
  'crown of horns, molten red cracks across the chest where seal crystals were torn from its heart, spiked tail, wings half spread',
  '최종 레이드 보스예요. 신화 변신 예시(근접)예요. 아주 크니까 30k 삼각형까지 괜찮아요.'),
]
BOSS_VAR = [
 ('boss_orcshaman', '오크 대주술사', '오크 요새 3층 보스(4시간)', 4, 'orc', 'an orc high shaman with a skull totem headdress and purple glowing tattoos', 'dark green skin, bone white, purple glow', '오크 보병 기본 모델을 리텍스처해 1.5배로 써요. 지팡이를 붙여요.', 1.5),
 ('boss_cryptpriest', '묘실의 사제', '망자의 지하 묘실 3층 보스(4시간)', 4, 'caster', 'an undead crypt priest in black and purple funeral vestments with a bone mask', 'black, deep purple, bone white', '타락한 수도사 기본 모델을 리텍스처해 1.3배로 써요.', 1.3),
]

# ------------------------------------------------------------- dungeons reuse field monsters
# 던전 전용 몬스터는 따로 만들지 않아요. 던전에는 비슷한 레벨·종류의 필드 몬스터를 그대로 배치해요.
is_dg = lambda z: '층)' in z
DG_MONS = [m for m in mons.values() if is_dg(m['zone'])]
PROMOTE = {'witch': '안개 마녀', 'knight': '타락한 경비병', 'slime': '마그마 슬라임'}  # 기본 모델이 던전 몬스터였던 가족
FALLBACK = {'ratman': ['kobold', 'goblin'], 'dragonkin': ['knight', 'drake'], 'naga': ['lizardman']}
fam_of = {}
for f in FAM:
    fam_of[f[1]] = f[0]
    for v in f[11]: fam_of[v[0]] = f[0]
FAM2 = []
for (fid, bname, ben, rig, pose, subj, h, pal, feat, negx, bnote, vars_) in FAM:
    keep = [v for v in vars_ if not is_dg(mons[v[0]]['zone'])]
    if not is_dg(mons[bname]['zone']):
        FAM2.append((fid, bname, ben, rig, pose, subj, h, pal, feat, negx, bnote, keep)); continue
    if fid not in PROMOTE: continue          # 필드에 하나도 없는 가족은 통째로 빼요
    pv = next(v for v in keep if v[0] == PROMOTE[fid])
    keep = [v for v in keep if v[0] != pv[0]]
    FAM2.append((fid, pv[0], ben, rig, pose, subj + ', specifically ' + pv[1], h, pv[2], feat, negx, bnote, keep))
FAM = FAM2
field = {n for f in FAM for n in [f[1]] + [v[0] for v in f[11]]}
fam_members = {f[0]: [f[1]] + [v[0] for v in f[11]] for f in FAM}
OVERRIDE = {'산성 슬라임': '마그마 슬라임', '저주 인형': '허수아비 골렘', '신전 해파리': '안개 세이렌', '바다 마녀': '안개 세이렌'}
def sub_for(m):
    if m['name'] in OVERRIDE: return OVERRIDE[m['name']]
    # 같은 가족(없으면 비슷한 가족) > 같은 역할 > 가까운 레벨 순으로 골라요.
    own = fam_of[m['name']]
    near = [own] if own in fam_members else FALLBACK[own]
    def score(n):
        c = mons[n]
        return abs(c['lv'] - m['lv']) + (0 if fam_of[n] in near else 15) + (0 if c['type'] == m['type'] else 6)
    return min(sorted(field), key=score)
DUNGEONS = {}
for m in DG_MONS:
    DUNGEONS.setdefault(m['zone'], []).append(dict(was=m['name'], lv=m['lv'], use=sub_for(m)))
dg_uses = {}
for z, rows in DUNGEONS.items():
    for r in rows: dg_uses.setdefault(r['use'], set()).add(z.split('(')[0])
for n in field:
    if n in dg_uses: mons[n] = dict(mons[n], zone=mons[n]['zone'] + ' · 던전: ' + ', '.join(sorted(dg_uses[n])))
mons = {n: m for n, m in mons.items() if n in field}

# ------------------------------------------------------------- build
seen = set()
NEG_HUM = NEG_BASE + ', weapon in hands, holding objects, A-pose, crossed arms'
NEG_BEAST = NEG_BASE + ', rider, saddle, human, standing on hind legs'
fam_info = {}
for (fid, bname, ben, rig, pose, subj, h, pal, feat, negx, bnote, vars_) in FAM:
    m = mons[bname]; seen.add(bname)
    members = [bname] + [v[0] for v in vars_]
    ps = [1 if n in P1 else P_for(n) for n in members]
    P = min(ps)
    neg = NEG_HUM if rig == 'humanoid' else (NEG_BEAST if rig == 'quad' else NEG_BASE)
    if fid == 'orcrider': neg = NEG_BASE + ', separate rider, weapon'
    fam_info[fid] = dict(name=bname, en=ben, rig=rig)
    add(id='m_' + fid, cat='monster', kind='base', name=bname, family=fid, P=P,
        lv=m['lv'], zone=m['zone'], typ=m['type'], size=m['size'],
        note=bnote, rig=rig, count=len(members),
        prompt=base_prompt(subj, h, pal, feat, pose), neg=neg,
        ownP=(1 if bname in P1 else P_for(bname)))
    for (vn, desc, vpal, vnote, sc) in vars_:
        assert vn in mons, vn
        assert vn not in seen, vn
        seen.add(vn); vm = mons[vn]
        add(id='m_' + fid + '_' + str(len(entries)), cat='monster', kind='var', name=vn, family=fid, P=(1 if vn in P1 else P_for(vn)),
            lv=vm['lv'], zone=vm['zone'], typ=vm['type'], size=vm['size'], note=vnote, scale=sc,
            base='m_' + fid, baseName=bname, rig=rig,
            prompt=var_prompt(ben, desc, vpal))
missing = [n for n in mons if n not in seen]
assert not missing, missing

for i, (nm, desc, size, note) in enumerate(PROPS):
    add(id='prop_%d' % i, cat='char', kind='prop', name='무기 소품: ' + nm, P=1 if nm in ('한손검', '기사 방패') else 2,
        zone='게임에서 손(hand_r)에 붙이는 소품', note=note, rig='prop',
        prompt=(f"A single game weapon prop: {desc}. Length {size}. Lying straight, centered, no hands, no character, "
                f"no base, no background. Game-ready low-poly, about 1-3k triangles, one mesh, textures baked in. {STYLE_C}."),
        neg='character, hand, multiple objects, background, text')

for (cid, nm, subj, h, pal, feat, note) in CH:
    add(id=cid, cat='char', kind='base', name=nm, P=1, zone='플레이어 캐릭터', note=note, rig='humanoid',
        prompt=base_prompt(subj, h, pal, feat, 'T'), neg=NEG_HUM + ', revealing armor, chainmail bikini')

for (nid, nm, where, P, subj, pal, feat, note) in NPC_BASE:
    add(id=nid, cat='npc', kind='base', name=nm, P=P, zone=where, note=note, rig='humanoid',
        prompt=base_prompt(subj, 'about 1.8 m tall' if 'woman' not in subj else 'about 1.7 m tall', pal, feat, 'T'), neg=NEG_HUM)
npc_en = {'npc_merchant': 'human merchant', 'npc_smith': 'human blacksmith', 'npc_teleport': 'robed human woman', 'npc_elder': 'old robed human'}
npc_nm = {n[0]: n[1] for n in NPC_BASE}
for (nid, nm, where, P, b, desc, pal, note) in NPC_VAR:
    add(id=nid, cat='npc', kind='var', name=nm, P=P, zone=where, note=note, base=b, baseName=npc_nm[b], rig='humanoid', scale=1.0,
        prompt=var_prompt(npc_en[b], desc, pal))

for (bid, nm, where, P, rig, pose, subj, h, pal, feat, note) in BOSS:
    neg = NEG_BASE + (', A-pose' if rig == 'humanoid' else ', rider, human')
    add(id=bid, cat='boss', kind='base', name=nm, P=P, zone=where, note=note, rig=rig,
        prompt=base_prompt(subj, h, pal, feat, pose), neg=neg)
for (bid, nm, where, P, fid, desc, pal, note, sc) in BOSS_VAR:
    add(id=bid, cat='boss', kind='var', name=nm, P=P, zone=where, note=note, base='m_' + fid, baseName=fam_info[fid]['name'],
        rig='humanoid', scale=sc, prompt=var_prompt(fam_info[fid]['en'], desc, pal))

# transformation examples (not new models)
TF = [('일반', '어린 늑대', '산적 궁수', '독버섯 인간'), ('고급', '바위 트롤', '협곡 하피', '떠도는 망령'),
      ('희귀', '오크 전투대장', '약탈자 석궁수', '오크 주술사'), ('영웅', '설인 전사', '얼음 궁수 해골', '안개 마녀'),
      ('전설', '불꽃 거인', '성벽 석궁수', '용 무덤 사령술사'), ('신화', '흑룡 드라엔', '붉은 모래 여왕', '대마녀 모르가')]
byname = {}
for e in entries:
    byname[e['name'].split(' (')[0]] = e['id']
tf = []
for g, a, b, c in TF:
    for kind, n in (('근접형', a), ('원거리형', b), ('마법형', c)):
        assert n in byname, n
        tf.append(dict(grade=g, kind=kind, name=n, id=byname[n]))

json.dump(dict(entries=entries, tf=tf, dungeons=[dict(zone=z, rows=r) for z, r in DUNGEONS.items()]), open(os.path.join(D, 'data.json'), 'w'), ensure_ascii=False)
from collections import Counter
print(len(entries), Counter((e['cat'], e['kind']) for e in entries))
print(Counter(e['P'] for e in entries))
print('monsters', sum(1 for e in entries if e['cat'] == 'monster'))
