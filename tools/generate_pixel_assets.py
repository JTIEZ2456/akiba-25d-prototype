"""
Generates all crisp pixel-art assets for the Akihabara 2.5D/3D Beat-'em-up Prototype:
  - 3 Playable Characters (OL Scissor Dual-Blades, JK Odachi, Gloom Dragon Mecha Claws)
    * 64x64 10-frame sprite sheets (Normal + Broken-Outfit variants!)
    * 48x48 HUD portraits (Normal + Broken-Outfit variants!)
  - 3 Attribute Enemy Types (Camera Freak [Exposure], Street Bruiser [Masochism], Hooded Trapper [Isolation])
    * 64x64 6-frame sprite sheets
  - Separate Multi-Layer Akihabara Pixel Background PNGs (Blue Sky, 3 Clouds, 3 High-Rise Towers, 3 2-3F Akiba Shops)
  - Tileable 3D Street Floor Texture & 3D Vending Machine Pixel Textures!
"""
import os
import math
import random
from PIL import Image, ImageDraw

ROOT = r"f:\gemini\akiba-25d-prototype"
SPR_DIR = os.path.join(ROOT, "assets", "sprites")
BG_DIR  = os.path.join(ROOT, "assets", "bg")
TEX_DIR = os.path.join(ROOT, "assets", "textures_3d")
for d in (SPR_DIR, BG_DIR, TEX_DIR):
    os.makedirs(d, exist_ok=True)

INK = (20, 16, 30, 255)
WHITE = (255, 255, 255, 255)
SKIN = (255, 218, 192, 255)
SKIN_SH = (232, 178, 152, 255)
BLUSH = (255, 118, 156, 255)


def add_1px_outline(img, col=INK):
    w, h = img.size
    px = img.load()
    out = img.copy()
    opx = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 180:
                        opx[x, y] = col
                        break
    return out


def draw_rect_ol(d, box, fill, ol=INK):
    d.rectangle(box, fill=fill, outline=ol)


# ==============================================================================
# 1. PLAYABLE CHARACTER SPRITE SHEETS (64x64 x 10f) + PORTRAITS (48x48)
#    Frames: 0-1 Idle, 2-5 Walk/Run, 6 Hit1, 7 Hit2, 8 Hit3/Finisher, 9 Hurt/Assist
# ==============================================================================
CHAR_PALETTES = {
    "ol": {
        "hair": (78, 46, 52, 255), "hair_hi": (124, 78, 86, 255),
        "eye": (225, 42, 118, 255),
        "top": (244, 246, 252, 255), "top_sh": (200, 208, 224, 255),
        "accent": (228, 32, 108, 255),
        "skirt": (36, 40, 62, 255), "leg": (54, 46, 68, 255), "shoe": (210, 28, 72, 255),
        "fx": (248, 42, 138, 255), "fx2": (255, 190, 228, 255),
    },
    "jk": {
        "hair": (245, 202, 92, 255), "hair_hi": (255, 236, 158, 255),
        "eye": (42, 178, 232, 255),
        "top": (42, 54, 96, 255), "top_sh": (26, 34, 68, 255),
        "accent": (236, 48, 76, 255),
        "skirt": (182, 42, 74, 255), "leg": (246, 212, 186, 255), "shoe": (78, 46, 38, 255),
        "fx": (62, 232, 255, 255), "fx2": (255, 236, 130, 255),
    },
    "gloom": {
        "hair": (46, 42, 74, 255), "hair_hi": (84, 78, 124, 255),
        "eye": (132, 252, 118, 255),
        "top": (44, 46, 62, 255), "top_sh": (28, 30, 44, 255),
        "accent": (122, 248, 104, 255),
        "skirt": (34, 32, 48, 255), "leg": (36, 34, 48, 255), "shoe": (88, 52, 152, 255),
        "fx": (152, 72, 255, 255), "fx2": (132, 255, 118, 255),
    },
}


def draw_character_frame(cid, frame_idx, broken=False):
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pal = CHAR_PALETTES[cid]

    # Pose kinematics per frame (0-1 Idle, 2-5 Walk/Run, 6-8 Combo, 9 Hurt/Drop)
    bob = 0
    lean = 0
    l_leg_dx, r_leg_dx = -3, 3
    l_leg_dy, r_leg_dy = 0, 0
    arm_x, arm_y = 6, 0
    atk_phase = 0

    if frame_idx == 1:
        bob = 1
    elif frame_idx == 2:
        bob, lean, l_leg_dx, r_leg_dx, l_leg_dy, r_leg_dy = 0, 2, -7, 7, 0, -2
    elif frame_idx == 3:
        bob, lean, l_leg_dx, r_leg_dx, l_leg_dy, r_leg_dy = -2, 3, -2, 4, -3, 0
    elif frame_idx == 4:
        bob, lean, l_leg_dx, r_leg_dx, l_leg_dy, r_leg_dy = 0, 2, 7, -7, -2, 0
    elif frame_idx == 5:
        bob, lean, l_leg_dx, r_leg_dx, l_leg_dy, r_leg_dy = -2, 3, 4, -2, 0, -3
    elif frame_idx == 6:  # Hit 1 forward lunge
        bob, lean, l_leg_dx, r_leg_dx, arm_x, arm_y, atk_phase = 2, 5, -9, 10, 14, -1, 1
    elif frame_idx == 7:  # Hit 2 upward/cross slash
        bob, lean, l_leg_dx, r_leg_dx, arm_x, arm_y, atk_phase = -1, 3, -7, 9, 13, -7, 2
    elif frame_idx == 8:  # Hit 3 heavy finisher
        bob, lean, l_leg_dx, r_leg_dx, arm_x, arm_y, atk_phase = 3, 7, -10, 12, 16, 1, 3
    elif frame_idx == 9:  # Hurt / Assist Drop
        bob, lean, l_leg_dx, r_leg_dx, l_leg_dy, r_leg_dy, arm_x, arm_y = -2, -3, -5, 5, -2, -1, -4, -3

    cx = 28 + lean
    gy = 60
    hip_y = 44 + bob
    sh_y = 30 + bob
    head_y = 19 + bob

    # Back hair / dragon mecha back-pack / twin-tails
    if cid == "ol":
        d.polygon([(cx - 10, head_y - 4), (cx - 15, sh_y + 10), (cx - 5, sh_y + 12), (cx - 3, head_y + 2)], fill=pal["hair"])
    elif cid == "jk":
        # Twin-tails bouncing
        ty = head_y + 2 + (2 if bob < 0 else 0)
        d.polygon([(cx - 8, head_y - 3), (cx - 16, ty + 8), (cx - 11, ty + 14), (cx - 5, ty + 2)], fill=pal["hair"])
        d.polygon([(cx + 5, head_y - 5), (cx + 12, ty + 4), (cx + 9, ty + 10), (cx + 4, ty)], fill=pal["hair_hi"])
    elif cid == "gloom":
        # Bulky Dragon Mecha dorsal exo-spine & glowing neon tail behind her!
        d.polygon([(cx - 12, sh_y - 4), (cx - 21, sh_y + 4), (cx - 17, hip_y + 4), (cx - 7, hip_y)], fill=(62, 46, 102, 255))
        d.line([(cx - 18, sh_y + 4), (cx - 13, sh_y + 12)], fill=pal["accent"], width=2)
        d.polygon([(cx - 9, head_y - 6), (cx - 13, sh_y + 7), (cx - 4, sh_y + 7)], fill=pal["hair"])

    # Legs (Back leg then Front leg)
    for lx, ldy, shade in [(cx + l_leg_dx, l_leg_dy, True), (cx + r_leg_dx, r_leg_dy, False)]:
        lcol = tuple(max(0, c - 22) for c in pal["leg"][:3]) + (255,) if shade else pal["leg"]
        d.line([(cx + (l_leg_dx // 3 if shade else r_leg_dx // 3), hip_y), (lx, gy - 4 + ldy)], fill=lcol, width=4)
        # Socks / Boots / Shoes
        if cid == "jk":
            d.rectangle([lx - 2, gy - 9 + ldy, lx + 3, gy - 3 + ldy], fill=WHITE)
        d.rectangle([lx - 2, gy - 4 + ldy, lx + 4, gy + ldy], fill=pal["shoe"])

    # Torso & Outfit (Normal vs Broken-Outfit 破衣 visual cue!)
    if not broken:
        d.polygon([(cx - 6, sh_y), (cx + 6, sh_y), (cx + 7, hip_y + 4), (cx - 7, hip_y + 4)], fill=pal["skirt"])
        d.rectangle([cx - 6, sh_y, cx + 6, hip_y - 2], fill=pal["top"])
        d.rectangle([cx - 6, sh_y + 6, cx + 6, hip_y - 2], fill=pal["top_sh"])
        # Iconic details
        if cid == "ol":
            d.line([(cx + 1, sh_y + 1), (cx + 2, hip_y - 3)], fill=pal["accent"], width=2)  # crimson tie/accent
        elif cid == "jk":
            d.rectangle([cx - 6, sh_y, cx + 6, sh_y + 4], fill=WHITE)
            d.rectangle([cx + 1, sh_y + 4, cx + 4, sh_y + 8], fill=pal["accent"])  # red sailor bow
            d.line([(cx - 6, hip_y + 2), (cx + 6, hip_y + 2)], fill=WHITE, width=1)
        elif cid == "gloom":
            # Exo-armor chest plates + glowing lime core
            d.rectangle([cx - 7, sh_y + 1, cx + 7, sh_y + 10], fill=(72, 54, 118, 255))
            d.rectangle([cx - 1, sh_y + 4, cx + 3, sh_y + 7], fill=pal["accent"])
    else:
        # BROKEN OUTFIT (破衣): Rumpled/torn edges + exposed shoulder/midriff skin + tattered hem + glowing aura sparks!
        d.polygon([(cx - 6, hip_y - 2), (cx + 6, hip_y - 2), (cx + 7, hip_y + 2), (cx + 2, hip_y + 4), (cx - 3, hip_y + 1), (cx - 7, hip_y + 4)], fill=pal["skirt"])
        d.rectangle([cx - 6, sh_y, cx + 6, hip_y - 2], fill=SKIN)
        # Torn upper garment diagonal slash
        d.polygon([(cx - 6, sh_y + 1), (cx + 5, sh_y + 3), (cx + 2, hip_y - 4), (cx - 6, hip_y - 5)], fill=pal["top"])
        d.line([(cx - 2, sh_y + 2), (cx + 4, hip_y - 4)], fill=pal["accent"], width=2)
        if cid == "gloom":
            d.rectangle([cx - 2, sh_y + 3, cx + 3, sh_y + 8], fill=pal["accent"])

    # Head & Hair & Anime Face (strictly facing RIGHT!)
    d.ellipse([cx - 7, head_y - 7, cx + 8, head_y + 8], fill=SKIN)
    # Hair bangs & top
    d.pieslice([cx - 8, head_y - 9, cx + 9, head_y + 6], 180, 360, fill=pal["hair"])
    d.rectangle([cx - 7, head_y - 5, cx + 7, head_y - 2], fill=pal["hair_hi"])
    # Bangs overhang
    if cid == "gloom":
        # Messy bangs partially shading eyes (signature gloomy look!)
        d.polygon([(cx - 6, head_y - 4), (cx + 8, head_y - 4), (cx + 6, head_y + 2), (cx - 5, head_y + 3)], fill=pal["hair"])
    else:
        d.polygon([(cx - 5, head_y - 5), (cx + 8, head_y - 4), (cx + 5, head_y), (cx - 4, head_y)], fill=pal["hair"])
    # Crisp anime eye facing right
    d.rectangle([cx + 2, head_y, cx + 6, head_y + 4], fill=WHITE)
    d.rectangle([cx + 4, head_y + 1, cx + 6, head_y + 4], fill=pal["eye"])
    d.point((cx + 5, head_y + 1), fill=WHITE)
    # Blush (stronger when broken!)
    if broken:
        d.rectangle([cx + 1, head_y + 4, cx + 4, head_y + 5], fill=BLUSH)
        d.rectangle([cx + 5, head_y + 4, cx + 7, head_y + 5], fill=BLUSH)
    else:
        d.point((cx + 3, head_y + 4), fill=BLUSH)

    # Front Arm + Signature Weapon + Crisp 1-Bit Pixel Slash VFX!
    hx, hy = cx + arm_x, sh_y + 5 + arm_y
    d.line([(cx + 2, sh_y + 3), (hx, hy)], fill=SKIN if broken else pal["top"], width=3)

    if cid == "ol":
        # Twin Split-Scissor Blades (silver steel + crimson finger rings!)
        if atk_phase == 0:
            # Crossed scissor blades ready
            d.line([(hx, hy), (hx + 14, hy - 7)], fill=(215, 226, 244, 255), width=3)
            d.line([(hx, hy + 2), (hx + 12, hy + 7)], fill=(178, 192, 218, 255), width=2)
            d.ellipse([hx - 4, hy - 2, hx + 1, hy + 3], outline=pal["accent"], width=2)
        elif atk_phase == 1:
            d.line([(hx, hy), (hx + 18, hy - 2)], fill=WHITE, width=3)
            d.arc([cx - 6, hy - 14, cx + 34, hy + 10], -35, 75, fill=pal["fx"], width=5)
            d.arc([cx - 4, hy - 13, cx + 33, hy + 9], -32, 68, fill=WHITE, width=2)
        elif atk_phase == 2:
            d.line([(hx, hy), (hx + 16, hy - 12)], fill=WHITE, width=3)
            d.arc([cx - 4, hy - 22, cx + 34, hy + 16], -75, 45, fill=pal["fx"], width=5)
            d.arc([cx - 2, hy - 20, cx + 33, hy + 14], -70, 40, fill=pal["fx2"], width=2)
        elif atk_phase == 3:
            # X-Cross Giant Scissor Snip!
            d.line([(cx + 6, sh_y - 12), (cx + 34, hip_y + 12)], fill=pal["fx"], width=5)
            d.line([(cx + 6, hip_y + 12), (cx + 34, sh_y - 12)], fill=pal["fx"], width=5)
            d.line([(cx + 8, sh_y - 10), (cx + 32, hip_y + 10)], fill=WHITE, width=2)
            d.line([(cx + 8, hip_y + 10), (cx + 32, sh_y - 10)], fill=WHITE, width=2)

    elif cid == "jk":
        # Huge Curved Odachi (大太刀)
        if atk_phase == 0:
            d.line([(hx - 2, hy + 2), (hx + 22, hy - 14)], fill=(225, 236, 252, 255), width=3)
            d.line([(hx - 6, hy + 5), (hx - 1, hy + 1)], fill=pal["accent"], width=3)
        elif atk_phase == 1:
            d.line([(hx, hy), (hx + 22, hy + 1)], fill=WHITE, width=3)
            d.arc([cx - 8, hy - 12, cx + 36, hy + 12], -25, 85, fill=pal["fx"], width=6)
            d.arc([cx - 6, hy - 11, cx + 35, hy + 10], -22, 80, fill=WHITE, width=2)
        elif atk_phase == 2:
            d.line([(hx, hy), (hx + 18, hy - 16)], fill=WHITE, width=3)
            d.arc([cx - 6, hy - 24, cx + 36, hy + 18], -85, 50, fill=pal["fx"], width=6)
            d.arc([cx - 4, hy - 22, cx + 35, hy + 16], -80, 45, fill=pal["fx2"], width=2)
        elif atk_phase == 3:
            # Massive Full-Arc Odachi Cleave!
            d.arc([cx - 12, sh_y - 24, cx + 36, gy], -110, 45, fill=pal["fx"], width=7)
            d.arc([cx - 10, sh_y - 22, cx + 35, gy - 2], -105, 42, fill=pal["fx2"], width=3)
            d.arc([cx - 9, sh_y - 21, cx + 35, gy - 2], -102, 38, fill=WHITE, width=2)

    elif cid == "gloom":
        # Massive Dragon Mecha Gauntlet Claws (龍爪機甲!)
        gx, gy_c = hx + 2, hy
        d.polygon([(gx - 4, gy_c - 5), (gx + 9, gy_c - 6), (gx + 12, gy_c + 2), (gx + 6, gy_c + 7), (gx - 4, gy_c + 5)], fill=(78, 56, 134, 255))
        # 3 Glowing neon-lime dragon claws!
        d.line([(gx + 9, gy_c - 4), (gx + 15, gy_c - 7)], fill=pal["accent"], width=2)
        d.line([(gx + 10, gy_c),     (gx + 17, gy_c)],     fill=pal["accent"], width=2)
        d.line([(gx + 8, gy_c + 4),  (gx + 14, gy_c + 7)], fill=pal["accent"], width=2)
        if atk_phase in (1, 2, 3):
            # Triple Parallel Dragon-Claw Rending Slash!
            off = -6 if atk_phase == 2 else (4 if atk_phase == 3 else 0)
            for k in (-6, 0, 6):
                d.arc([cx + 2, sh_y - 12 + k + off, cx + 35, hip_y + 12 + k + off], -65, 55, fill=pal["fx"], width=3)
                d.arc([cx + 4, sh_y - 11 + k + off, cx + 34, hip_y + 11 + k + off], -60, 50, fill=pal["fx2"], width=1)

    return add_1px_outline(im, INK)


def draw_portrait(cid, broken=False):
    im = Image.new("RGBA", (48, 48), (24, 22, 38, 255))
    d = ImageDraw.Draw(im)
    pal = CHAR_PALETTES[cid]
    # Stylized background badge
    bg_c = tuple(max(20, c // 3) for c in pal["fx"][:3]) + (255,)
    d.rectangle([2, 2, 45, 45], fill=bg_c, outline=pal["fx"] if not broken else BLUSH, width=2)
    # Shoulders
    d.polygon([(6, 46), (14, 34), (34, 34), (42, 46)], fill=SKIN if broken else pal["top"])
    if broken:
        d.polygon([(8, 46), (16, 36), (26, 42), (18, 46)], fill=pal["top"])
        d.line([(16, 36), (30, 44)], fill=pal["accent"], width=2)
    else:
        d.rectangle([21, 36, 27, 45], fill=pal["accent"])
    # Back hair
    d.ellipse([9, 7, 39, 41], fill=pal["hair"])
    # Face
    d.ellipse([14, 12, 34, 34], fill=SKIN)
    # Bangs
    d.pieslice([12, 8, 36, 28], 180, 360, fill=pal["hair"])
    d.rectangle([15, 13, 33, 16], fill=pal["hair_hi"])
    if cid == "gloom":
        d.polygon([(14, 14), (34, 14), (32, 23), (14, 24)], fill=pal["hair"])
    # Eyes
    for ex in (18, 27):
        d.rectangle([ex, 21, ex + 4, 26], fill=WHITE)
        d.rectangle([ex + 1, 22, ex + 4, 26], fill=pal["eye"])
        d.point((ex + 2, 22), fill=WHITE)
    # Blush & Mouth
    if broken:
        d.rectangle([16, 27, 21, 29], fill=BLUSH)
        d.rectangle([27, 27, 32, 29], fill=BLUSH)
        d.ellipse([22, 29, 26, 32], fill=(220, 72, 108, 255))
    else:
        d.rectangle([17, 27, 20, 28], fill=BLUSH)
        d.rectangle([28, 27, 31, 28], fill=BLUSH)
        d.line([(22, 30), (26, 30)], fill=(170, 82, 86, 255), width=1)
    return im


# ==============================================================================
# 2. THREE ATTRIBUTE ENEMY SPRITE SHEETS (64x64 x 6f: 0-1 Idle, 2-3 Walk, 4 Atk, 5 Hurt)
# ==============================================================================
def draw_enemy_frame(etype, f):
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bob = 1 if f == 1 else (-1 if f in (2, 4) else 0)
    l_dx, r_dx = (-4, 4) if f in (0, 1) else ((-8, 8) if f == 2 else ((8, -8) if f == 3 else (-6, 9)))
    cx = 32 + (4 if f == 4 else (-3 if f == 5 else 0))
    gy = 60
    hip_y = 44 + bob
    sh_y = 26 + bob
    head_y = 17 + bob

    if etype == "camera":
        # 📷 Exposure Freak (遠程照相機怪人 — beige trenchcoat + chunky DSLR flash!)
        coat = (158, 134, 102, 255) if f != 5 else (255, 190, 190, 255)
        coat_sh = (118, 96, 72, 255)
        d.line([(cx + l_dx, hip_y), (cx + l_dx, gy - 2)], fill=(46, 44, 58, 255), width=4)
        d.line([(cx + r_dx, hip_y), (cx + r_dx, gy - 2)], fill=(58, 56, 72, 255), width=4)
        d.polygon([(cx - 9, sh_y), (cx + 9, sh_y), (cx + 12, hip_y + 8), (cx - 12, hip_y + 8)], fill=coat)
        d.rectangle([cx - 8, sh_y + 10, cx + 8, hip_y + 6], fill=coat_sh)
        d.ellipse([cx - 6, head_y - 6, cx + 7, head_y + 6], fill=(230, 196, 174, 255))
        d.rectangle([cx - 7, head_y - 7, cx + 8, head_y - 3], fill=(48, 44, 56, 255))  # cap/hair
        # Chunky Pixel Camera held forward!
        cam_x = cx + (12 if f == 4 else 8)
        d.rectangle([cam_x - 4, sh_y + 2, cam_x + 7, sh_y + 10], fill=(40, 44, 56, 255), outline=WHITE)
        d.rectangle([cam_x + 5, sh_y + 4, cam_x + 10, sh_y + 8], fill=(110, 220, 255, 255))
        if f == 4:
            # Blinding Flash Cone!
            d.polygon([(cam_x + 10, sh_y + 6), (cam_x + 28, sh_y - 8), (cam_x + 28, sh_y + 20)], fill=(255, 245, 140, 220))
            d.line([(cam_x + 10, sh_y + 6), (cam_x + 26, sh_y + 6)], fill=WHITE, width=3)

    elif etype == "bruiser":
        # 🏏 Masochism Brawler (近戰肢體/武器敵人 — bulky punk jacket + spiked iron bat!)
        jkt = (168, 44, 56, 255) if f != 5 else (255, 200, 200, 255)
        d.line([(cx + l_dx, hip_y), (cx + l_dx, gy - 2)], fill=(38, 42, 60, 255), width=5)
        d.line([(cx + r_dx, hip_y), (cx + r_dx, gy - 2)], fill=(48, 52, 74, 255), width=5)
        d.polygon([(cx - 11, sh_y - 2), (cx + 11, sh_y - 2), (cx + 9, hip_y + 4), (cx - 9, hip_y + 4)], fill=jkt)
        d.rectangle([cx - 5, sh_y + 2, cx + 5, hip_y + 2], fill=(32, 28, 38, 255))
        d.ellipse([cx - 6, head_y - 6, cx + 7, head_y + 6], fill=(228, 186, 162, 255))
        d.polygon([(cx - 6, head_y - 5), (cx + 2, head_y - 11), (cx + 9, head_y - 4)], fill=(235, 160, 48, 255))  # pompadour!
        # Heavy Spiked Bat
        if f == 4:
            d.line([(cx + 6, sh_y + 6), (cx + 28, sh_y + 10)], fill=(155, 162, 182, 255), width=5)
            d.arc([cx - 2, sh_y - 8, cx + 32, hip_y + 8], -55, 55, fill=(255, 128, 62, 240), width=4)
        else:
            d.line([(cx + 5, sh_y + 4), (cx + 16, sh_y - 12)], fill=(155, 162, 182, 255), width=4)

    elif etype == "trapper":
        # 🕸️ Isolation Trapper (覆面禁錮敵人 — dark violet hooded cultist/stalker + shadow snare chains!)
        robe = (66, 44, 108, 255) if f != 5 else (235, 200, 255, 255)
        d.line([(cx + l_dx, hip_y), (cx + l_dx, gy - 2)], fill=(30, 24, 48, 255), width=4)
        d.line([(cx + r_dx, hip_y), (cx + r_dx, gy - 2)], fill=(40, 32, 62, 255), width=4)
        d.polygon([(cx - 10, sh_y), (cx + 10, sh_y), (cx + 13, hip_y + 10), (cx - 13, hip_y + 10)], fill=robe)
        # Hooded mask with glowing cyan slit
        d.polygon([(cx - 8, head_y + 6), (cx - 7, head_y - 8), (cx + 8, head_y - 8), (cx + 9, head_y + 6)], fill=(44, 30, 74, 255))
        d.rectangle([cx + 1, head_y - 1, cx + 7, head_y + 1], fill=(120, 245, 255, 255))
        if f == 4:
            # Binding dark-violet snare net thrust forward!
            d.line([(cx + 8, sh_y + 6), (cx + 29, sh_y + 4)], fill=(180, 96, 255, 255), width=3)
            d.ellipse([cx + 18, sh_y - 6, cx + 31, sh_y + 14], outline=(160, 240, 255, 240), width=2)
        else:
            d.line([(cx + 6, sh_y + 6), (cx + 15, sh_y + 14)], fill=(160, 92, 235, 255), width=2)

    return add_1px_outline(im, INK)


# ==============================================================================
# 3. SEPARATE MULTI-LAYER AKIHABARA PIXEL BACKGROUND ASSETS
#    Layers: Blue Sky -> Clouds -> High-Rise Towers -> 2-3F Akiba Shops -> 3D Floor & 3D Vending!
# ==============================================================================
def gen_sky():
    w, h = 320, 180
    im = Image.new("RGBA", (w, h))
    px = im.load()
    # Crisp Bayer 4x4 ordered-dithered bright anime Tokyo blue sky!
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    stops = [
        (46, 118, 214),
        (72, 152, 236),
        (114, 188, 248),
        (166, 218, 254),
        (216, 240, 255),
    ]
    for y in range(h):
        t = (y / float(h - 1)) * (len(stops) - 1)
        i0 = min(len(stops) - 2, int(t))
        frac = t - i0
        for x in range(w):
            thr = (bayer[y & 3][x & 3] + 0.5) / 16.0
            c = stops[i0 + 1] if frac > thr else stops[i0]
            px[x, y] = c + (255,)
    im.save(os.path.join(BG_DIR, "bg_sky.png"))


def gen_clouds():
    specs = [
        ("bg_cloud_1.png", 128, 48, [(28, 30, 18), (50, 22, 22), (76, 24, 19), (98, 31, 14)]),
        ("bg_cloud_2.png", 112, 44, [(24, 28, 15), (48, 20, 19), (74, 25, 16), (90, 30, 12)]),
        ("bg_cloud_3.png", 96,  40, [(22, 26, 13), (44, 19, 17), (68, 24, 14)]),
    ]
    for name, w, h, puffs in specs:
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Cool sky-blue underside
        for x, y, r in puffs:
            d.ellipse([x - r, y - r + 4, x + r, y + r], fill=(182, 214, 244, 255))
        # Flat crisp bottom cloud base
        min_x = min(x - r for x, _, r in puffs) + 4
        max_x = max(x + r for x, _, r in puffs) - 4
        base_y = max(y + r for _, y, r in puffs) - 3
        d.rectangle([min_x, base_y - 6, max_x, base_y], fill=(182, 214, 244, 255))
        # Warm bright white upper puffs
        for x, y, r in puffs:
            d.ellipse([x - r + 1, y - r, x + r - 1, y + r - 5], fill=(248, 252, 255, 255))
        im.save(os.path.join(BG_DIR, name))


def gen_highrises():
    # 3 distinct distant Tokyo skyscrapers (UDX glass tower, radio-mast tower, twin office block)
    specs = [
        ("bg_highrise_1.png", (98, 128, 172, 255), (72, 96, 138, 255), (144, 186, 226, 255), "udx"),
        ("bg_highrise_2.png", (88, 114, 162, 255), (64, 86, 128, 255), (156, 196, 236, 255), "mast"),
        ("bg_highrise_3.png", (106, 132, 176, 255), (78, 102, 144, 255), (168, 206, 240, 255), "twin"),
    ]
    for name, body, shad, win, kind in specs:
        im = Image.new("RGBA", (160, 220), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if kind == "udx":
            d.rectangle([16, 26, 144, 219], fill=body, outline=(52, 72, 108, 255))
            d.rectangle([118, 26, 144, 219], fill=shad)
            d.rectangle([30, 14, 130, 26], fill=shad)
            for y in range(36, 210, 10):
                d.rectangle([22, y, 114, y + 5], fill=win)
                d.rectangle([122, y, 140, y + 5], fill=(108, 142, 182, 255))
        elif kind == "mast":
            # Tall spire + red beacon
            d.line([(80, 4), (80, 40)], fill=(66, 86, 124, 255), width=2)
            d.rectangle([78, 3, 82, 7], fill=(242, 62, 86, 255))
            d.rectangle([38, 40, 122, 219], fill=body, outline=(50, 68, 102, 255))
            d.rectangle([98, 40, 122, 219], fill=shad)
            for y in range(50, 210, 12):
                for x in range(44, 94, 10):
                    d.rectangle([x, y, x + 6, y + 7], fill=win)
        elif kind == "twin":
            d.rectangle([12, 48, 76, 219], fill=body, outline=(52, 72, 108, 255))
            d.rectangle([82, 24, 148, 219], fill=body, outline=(52, 72, 108, 255))
            d.rectangle([128, 24, 148, 219], fill=shad)
            for y in range(58, 212, 11):
                for x in range(18, 70, 9):
                    d.rectangle([x, y, x + 5, y + 6], fill=win)
            for y in range(34, 212, 11):
                for x in range(88, 124, 9):
                    d.rectangle([x, y, x + 5, y + 6], fill=win)
        im.save(os.path.join(BG_DIR, name))


def gen_akiba_2f_3f_buildings():
    # 3 distinct iconic Akihabara 2-3F buildings (separate transparent PNGs!)
    # 1) Arcade / Retro Game Center (3F, red/blue neon vertical signs)
    im = Image.new("RGBA", (160, 180), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 18, 146, 179], fill=(208, 212, 224, 255), outline=INK)
    d.rectangle([128, 18, 146, 179], fill=(166, 172, 192, 255), outline=INK)
    # Roof parapet + AC box
    d.rectangle([10, 12, 150, 20], fill=(112, 118, 140, 255), outline=INK)
    d.rectangle([28, 4, 52, 12], fill=(158, 166, 184, 255), outline=INK)
    # 3F & 2F glass windows
    for fy in (32, 78):
        for wx in (24, 58, 92):
            d.rectangle([wx, fy, wx + 26, fy + 32], fill=(56, 86, 138, 255), outline=INK)
            d.line([(wx + 4, fy + 4), (wx + 12, fy + 28)], fill=(128, 188, 242, 255), width=2)
    # Big Red "GAME" Arcade horizontal header + vertical blue/red neon signs!
    d.rectangle([18, 116, 142, 134], fill=(224, 34, 62, 255), outline=INK)
    for x in range(28, 132, 14):
        d.rectangle([x, 120, x + 8, 130], fill=(255, 244, 175, 255))
    # Vertical Akiba protruding neon signboards!
    d.rectangle([2, 24, 16, 110], fill=(28, 122, 236, 255), outline=INK)
    for y in range(32, 102, 14):
        d.rectangle([5, y, 13, y + 8], fill=WHITE)
    d.rectangle([144, 34, 158, 106], fill=(242, 42, 128, 255), outline=INK)
    for y in range(42, 98, 14):
        d.rectangle([147, y, 155, y + 8], fill=(255, 236, 125, 255))
    # 1F Arcade entrance + glowing cabinets inside
    d.rectangle([24, 136, 124, 179], fill=(32, 30, 52, 255), outline=INK)
    for cx_m in (32, 54, 76, 98):
        d.rectangle([cx_m, 152, cx_m + 14, 178], fill=(64, 54, 104, 255), outline=INK)
        d.rectangle([cx_m + 2, 155, cx_m + 12, 164], fill=(92, 236, 255, 255))
    im.save(os.path.join(BG_DIR, "bg_building_3f_arcade.png"))

    # 2) Maid Cafe & Figure Shop (2-3F, warm cream + hot-pink awning & anime poster!)
    im = Image.new("RGBA", (160, 168), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([16, 20, 144, 167], fill=(242, 224, 212, 255), outline=INK)
    d.rectangle([126, 20, 144, 167], fill=(208, 184, 172, 255), outline=INK)
    d.rectangle([12, 14, 148, 22], fill=(218, 72, 132, 255), outline=INK)
    # Huge anime billboard poster on 2F/3F facade!
    d.rectangle([26, 28, 92, 102], fill=(255, 178, 216, 255), outline=INK)
    d.ellipse([40, 38, 78, 76], fill=(255, 224, 202, 255), outline=INK)
    d.pieslice([38, 34, 80, 62], 180, 360, fill=(242, 68, 142, 255))
    d.rectangle([30, 82, 88, 96], fill=(238, 26, 122, 255))
    # 2F Cafe balcony window
    d.rectangle([98, 34, 122, 92], fill=(82, 124, 172, 255), outline=INK)
    # Striped pink/white awning
    for i, ax in enumerate(range(18, 142, 12)):
        d.rectangle([ax, 108, min(142, ax + 12), 124], fill=(242, 64, 136, 255) if i % 2 == 0 else WHITE, outline=INK)
    # 1F Warm Cafe Window & Door
    d.rectangle([24, 124, 84, 162], fill=(255, 232, 178, 255), outline=INK)
    d.rectangle([94, 124, 128, 167], fill=(116, 62, 74, 255), outline=INK)
    # Vertical yellow/pink maid sign
    d.rectangle([2, 32, 16, 108], fill=(255, 212, 78, 255), outline=INK)
    for y in range(40, 100, 14):
        d.rectangle([5, y, 13, y + 8], fill=(228, 32, 112, 255))
    im.save(os.path.join(BG_DIR, "bg_building_2f_maid.png"))

    # 3) Electronics & Radio Center (3F, dark slate + bright yellow/cyan banners!)
    im = Image.new("RGBA", (160, 184), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 16, 146, 183], fill=(142, 152, 174, 255), outline=INK)
    d.rectangle([126, 16, 146, 183], fill=(104, 114, 138, 255), outline=INK)
    d.rectangle([10, 10, 150, 18], fill=(64, 72, 94, 255), outline=INK)
    # Bright Yellow Akiba "RADIO / PC" horizontal sign across 3F
    d.rectangle([18, 24, 142, 46], fill=(255, 224, 48, 255), outline=INK)
    for x in range(26, 134, 16):
        d.rectangle([x, 29, x + 10, 41], fill=(28, 32, 54, 255))
    # 2F Windows + AC condensers
    for wx in (22, 56, 90):
        d.rectangle([wx, 56, wx + 28, 96], fill=(48, 72, 114, 255), outline=INK)
        d.rectangle([wx + 2, 100, wx + 20, 112], fill=(208, 214, 226, 255), outline=INK)
    # 1F Shutter & Electronics display counter
    d.rectangle([18, 118, 142, 134], fill=(28, 198, 232, 255), outline=INK)
    d.rectangle([22, 134, 134, 183], fill=(42, 48, 68, 255), outline=INK)
    for sx in (28, 64, 100):
        d.rectangle([sx, 142, sx + 26, 166], fill=(110, 232, 255, 255), outline=INK)
    # Protruding cyan vertical signboard
    d.rectangle([144, 22, 158, 116], fill=(38, 208, 238, 255), outline=INK)
    for y in range(30, 108, 14):
        d.rectangle([147, y, 155, y + 8], fill=(22, 26, 44, 255))
    im.save(os.path.join(BG_DIR, "bg_building_3f_elec.png"))


# ==============================================================================
# 4. 3D OBJECT PIXEL TEXTURES (3D Street Floor + 3D Akiba Vending Machine!)
# ==============================================================================
def gen_3d_textures():
    # Tileable 128x128 Akihabara Street Floor (Sidewalk + Yellow Tactile Strip + Curb + Asphalt + White Stripes!)
    # UV V=0 (top, Z back) -> Sidewalk; V=0.45 -> Yellow tactile tiles; V=0.55 -> Curb; V=0.6..1.0 -> Asphalt road!
    w, h = 128, 128
    im = Image.new("RGBA", (w, h), (78, 82, 96, 255))
    d = ImageDraw.Draw(im)
    rng = random.Random(42)

    # 1) Back Sidewalk tiles (y: 0..54)
    d.rectangle([0, 0, w, 54], fill=(168, 174, 188, 255))
    for y in range(0, 54, 18):
        d.line([(0, y), (w, y)], fill=(124, 130, 146, 255), width=1)
        for x in range(0, w, 32):
            off = 16 if (y // 18) % 2 else 0
            d.line([((x + off) % w, y), ((x + off) % w, y + 18)], fill=(124, 130, 146, 255), width=1)
    # 2) Iconic Japanese Yellow Tactile Paving Strip (點字磚 y: 40..50)
    d.rectangle([0, 40, w, 50], fill=(238, 198, 48, 255))
    for x in range(2, w, 8):
        d.line([(x, 42), (x + 4, 42)], fill=(192, 148, 24, 255), width=1)
        d.line([(x, 45), (x + 4, 45)], fill=(192, 148, 24, 255), width=1)
        d.line([(x, 48), (x + 4, 48)], fill=(192, 148, 24, 255), width=1)
    # 3) Raised Stone Curb (y: 54..64)
    d.rectangle([0, 54, w, 60], fill=(198, 204, 218, 255))
    d.rectangle([0, 60, w, 64], fill=(92, 98, 114, 255))
    for x in range(0, w, 32):
        d.line([(x, 54), (x, 64)], fill=(72, 76, 92, 255), width=1)
    # 4) Dark Asphalt Road (y: 64..128) with crisp pixel speckle + white road edge + center dashed line
    d.rectangle([0, 64, w, 128], fill=(56, 60, 74, 255))
    for _ in range(360):
        rx, ry = rng.randint(0, w - 1), rng.randint(65, 127)
        c = (68, 72, 88, 255) if rng.random() > 0.5 else (44, 48, 62, 255)
        d.point((rx, ry), fill=c)
    d.rectangle([0, 70, w, 73], fill=(232, 238, 246, 255))     # Road shoulder white line
    d.rectangle([12, 102, 68, 108], fill=(236, 240, 248, 255)) # Center lane dashed stripe!
    im.save(os.path.join(TEX_DIR, "tex_street_floor.png"))

    # 3D Japanese Vending Machine Front & Side Pixel Textures (32x48)
    vm = Image.new("RGBA", (32, 48), (226, 46, 62, 255))
    vd = ImageDraw.Draw(vm)
    vd.rectangle([0, 0, 31, 47], outline=INK)
    # Glowing drink showcase window
    vd.rectangle([3, 4, 28, 26], fill=(224, 244, 255, 255), outline=INK)
    for row_y in (7, 14, 21):
        vd.line([(4, row_y + 3), (27, row_y + 3)], fill=(140, 160, 185, 255), width=1)
        for bx, bc in [(6, (235, 58, 76)), (11, (58, 178, 242)), (16, (92, 218, 92)), (21, (248, 188, 48))]:
            vd.rectangle([bx, row_y - 1, bx + 3, row_y + 2], fill=bc + (255,))
    # Coin slot + illuminated pickup flap
    vd.rectangle([21, 29, 27, 34], fill=(42, 46, 58, 255))
    vd.rectangle([4, 36, 27, 44], fill=(32, 34, 46, 255), outline=(140, 148, 168, 255))
    vm.save(os.path.join(TEX_DIR, "tex_vending_front.png"))

    vms = Image.new("RGBA", (24, 48), (186, 36, 52, 255))
    vsd = ImageDraw.Draw(vms)
    vsd.rectangle([0, 0, 23, 47], outline=INK)
    vsd.rectangle([2, 2, 21, 6], fill=(242, 244, 250, 255))
    vms.save(os.path.join(TEX_DIR, "tex_vending_side.png"))


def main():
    # Generate all 3 Playable Characters (Normal + Broken sheets + Portraits)
    for cid in ("ol", "jk", "gloom"):
        for broken in (False, True):
            sheet = Image.new("RGBA", (64 * 10, 64), (0, 0, 0, 0))
            for f in range(10):
                sheet.paste(draw_character_frame(cid, f, broken=broken), (f * 64, 0))
            suf = "_broken" if broken else ""
            sheet.save(os.path.join(SPR_DIR, f"char_{cid}{suf}.png"))
            draw_portrait(cid, broken=broken).save(os.path.join(SPR_DIR, f"portrait_{cid}{suf}.png"))
        print(f"[Assets] Built char_{cid} (normal + broken + portraits)")

    # Generate all 3 Attribute Enemies
    for etype in ("camera", "bruiser", "trapper"):
        sheet = Image.new("RGBA", (64 * 6, 64), (0, 0, 0, 0))
        for f in range(6):
            sheet.paste(draw_enemy_frame(etype, f), (f * 64, 0))
        sheet.save(os.path.join(SPR_DIR, f"enemy_{etype}.png"))
        print(f"[Assets] Built enemy_{etype}")

    gen_sky()
    gen_clouds()
    gen_highrises()
    gen_akiba_2f_3f_buildings()
    gen_3d_textures()
    print("[Assets] All Akihabara multi-layer BG & 3D pixel textures generated!")


if __name__ == "__main__":
    main()
