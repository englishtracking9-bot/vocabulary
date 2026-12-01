# -*- coding: utf-8 -*-
"""gen_picture_cards.py — 產生 🖼️ 圖解記憶卡
SVG → PNG（預覽，放 scripts/_cards_build/，不需上傳）→ WebP（images/cards/，App 用）＋ data/picture_cards.json

需求：rsvg-convert（librsvg）、Pillow、Noto Sans CJK TC 字型。
新增字：在 CARDS 區塊照格式 add(...)，id 必須是 vocab.json 已有的字 id（只用 id 對應，不碰 vocab.json 順序）。
"""
import json, os, subprocess, re
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "scripts", "_cards_build")
W, H = 1080, 1540
FONT = "Noto Sans CJK TC, sans-serif"

PALETTE = {
    1: ("#e65100", "#fff3e0"), 2: ("#2e7d32", "#e8f5e9"), 3: ("#1565c0", "#e3f2fd"),
    4: ("#c62828", "#ffebee"), 5: ("#6a1b9a", "#f3e5f5"), 6: ("#00838f", "#e0f7fa"),
    7: ("#ad1457", "#fce4ec"), 0: ("#455a64", "#eceff1"),
}

# ---------------- 小零件 ----------------
def kid(x, y, s=1.0, body="#5c6bc0", face="smile", skin="#ffd8a8"):
    """簡單小人：x,y 為頭中心"""
    r = 55 * s
    faces = {
        "smile": f'<path d="M{x-20*s} {y+15*s} Q{x} {y+35*s} {x+20*s} {y+15*s}" stroke="#333" stroke-width="{6*s}" fill="none" stroke-linecap="round"/>',
        "flat": f'<path d="M{x-18*s} {y+22*s} L{x+18*s} {y+22*s}" stroke="#333" stroke-width="{6*s}" stroke-linecap="round"/>',
        "o": f'<ellipse cx="{x}" cy="{y+22*s}" rx="{11*s}" ry="{9*s}" fill="#333"/>',
        "sad": f'<path d="M{x-18*s} {y+28*s} Q{x} {y+12*s} {x+18*s} {y+28*s}" stroke="#333" stroke-width="{6*s}" fill="none" stroke-linecap="round"/>',
        "sleep": f'<path d="M{x-14*s} {y+22*s} L{x+14*s} {y+22*s}" stroke="#333" stroke-width="{5*s}" stroke-linecap="round"/>',
    }
    eyes = (f'<path d="M{x-30*s} {y-5*s} q10 8 20 0 M{x+10*s} {y-5*s} q10 8 20 0" stroke="#333" stroke-width="{5*s}" fill="none"/>'
            if face == "sleep" else
            f'<circle cx="{x-20*s}" cy="{y-5*s}" r="{7*s}" fill="#333"/><circle cx="{x+20*s}" cy="{y-5*s}" r="{7*s}" fill="#333"/>')
    return (f'<rect x="{x-45*s}" y="{y+r-5*s}" width="{90*s}" height="{120*s}" rx="{35*s}" fill="{body}"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{skin}"/>{eyes}{faces[face]}')


def label(x, y, big, small, color, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="44" font-weight="900" fill="{color}" text-anchor="{anchor}">{big}</text>'
            f'<text x="{x}" y="{y+48}" font-size="32" fill="#777" text-anchor="{anchor}">{small}</text>')


def bubble(x, y, w, h, text, color, size=34):
    return (f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{h/2}" fill="#fff" stroke="{color}" stroke-width="5"/>'
            f'<text x="{x}" y="{y+size*0.35}" font-size="{size}" text-anchor="middle" fill="{color}" font-weight="700">{text}</text>')


# ---------------- 21＋3 張卡的內容 ----------------
# 每張：id, day, phon, pos, zh, tag, lines(3), en(1-2 行), zh_sent, tip, art(fn of color)
CARDS = []

def add(**k):
    CARDS.append(k)

# ===== Day 1：個性 (1) =====
add(id="arrogant", day=1, phon="/ˈær.ə.ɡənt/", pos="adj.", zh="傲慢的、自大的", tag="趣味拆字",
    lines=["arrog + ant（螞蟻）",
           "一隻戴著皇冠、鼻孔朝天的螞蟻，",
           "什麼都要別人服侍 → 傲慢的、自大的！"],
    en=["The arrogant player never passes", "the ball to his teammates."],
    zh_sent="那個傲慢的球員從不把球傳給隊友。",
    tip="口訣：鼻孔朝天的螞蟻 ant → arrogant",
    art=lambda c: f'''
<ellipse cx="540" cy="590" rx="320" ry="26" fill="#f1e4d0"/>
<!-- ant body -->
<ellipse cx="380" cy="470" rx="110" ry="80" fill="#5d4037"/>
<ellipse cx="545" cy="455" rx="70" ry="60" fill="#6d4c41"/>
<circle cx="660" cy="330" r="85" fill="#795548"/>
<path d="M330 540 l-40 60 M400 545 l-10 65 M520 505 l10 85 M570 500 l50 80" stroke="#4e342e" stroke-width="14" stroke-linecap="round"/>
<path d="M620 250 Q590 160 540 150 M690 248 Q720 160 770 140" stroke="#4e342e" stroke-width="10" fill="none" stroke-linecap="round"/>
<circle cx="540" cy="150" r="12" fill="#4e342e"/><circle cx="770" cy="140" r="12" fill="#4e342e"/>
<!-- crown -->
<path d="M600 255 L615 205 L645 240 L665 195 L690 240 L715 205 L725 258 Z" fill="#ffd54f" stroke="#ff8f00" stroke-width="4"/>
<!-- face: nose up, closed smug eyes -->
<path d="M640 320 q12 -10 24 0 M690 312 q12 -10 24 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>
<path d="M680 365 q25 -8 45 -30" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>
<!-- small servant ants -->
<g transform="translate(150,520) scale(.45)"><ellipse cx="0" cy="0" rx="70" ry="50" fill="#a1887f"/><circle cx="90" cy="-20" r="45" fill="#a1887f"/><circle cx="100" cy="-28" r="6" fill="#333"/></g>
<g transform="translate(870,520) scale(-.45,.45)"><ellipse cx="0" cy="0" rx="70" ry="50" fill="#a1887f"/><circle cx="90" cy="-20" r="45" fill="#a1887f"/><circle cx="100" cy="-28" r="6" fill="#333"/></g>
{bubble(300, 120, 360, 80, "本王最厲害！", c)}
{label(820, 420, "ant", "螞蟻", c)}
''')

add(id="naive", day=1, phon="/nɑˈiv/", pos="adj.", zh="天真的、幼稚的", tag="字源記憶",
    lines=["naive 和 native 是親戚：nat = 出生",
           "像「剛出生」的寶寶一樣，",
           "別人說什麼都相信 → 天真的！"],
    en=["It is naive to believe everything", "you read online."],
    zh_sent="相信網路上看到的每件事是很天真的。",
    tip="口訣：剛出生 (nat) 的寶寶最天真",
    art=lambda c: f'''
<rect x="60" y="0" width="960" height="620" rx="30" fill="#1a237e"/>
<circle cx="200" cy="80" r="4" fill="#fff"/><circle cx="420" cy="50" r="3" fill="#fff"/><circle cx="900" cy="300" r="4" fill="#fff"/><circle cx="130" cy="350" r="3" fill="#fff"/>
<!-- cheese moon -->
<circle cx="760" cy="170" r="120" fill="#ffd54f"/>
<circle cx="720" cy="140" r="20" fill="#ffca28"/><circle cx="800" cy="210" r="26" fill="#ffca28"/><circle cx="790" cy="120" r="12" fill="#ffca28"/>
{bubble(760, 330, 380, 72, "月亮是起司做的！", "#ff8f00", 32)}
<!-- baby -->
<circle cx="380" cy="400" r="95" fill="#ffd8a8"/>
<path d="M370 305 q10 -30 30 -10" stroke="#8d6e63" stroke-width="6" fill="none"/>
<circle cx="345" cy="390" r="14" fill="#333"/><circle cx="415" cy="390" r="14" fill="#333"/>
<circle cx="350" cy="384" r="5" fill="#fff"/><circle cx="420" cy="384" r="5" fill="#fff"/>
<ellipse cx="380" cy="445" rx="20" ry="14" fill="#e57373"/>
<rect x="300" y="490" width="160" height="110" rx="50" fill="#f8bbd0"/>
<!-- bottle -->
<rect x="470" y="450" width="40" height="90" rx="12" fill="#e3f2fd" stroke="#90caf9" stroke-width="4"/>
<rect x="478" y="430" width="24" height="24" rx="8" fill="#ffcc80"/>
<text x="560" y="560" font-size="44" font-weight="900" fill="#fff">nat = 出生</text>
''')

add(id="eccentric", day=1, phon="/ɪkˈsɛn.trɪk/", pos="adj.", zh="古怪的、異於常人的", tag="字根拆解",
    lines=["ec- = 出去　centr = 中心（center）",
           "跑「出中心」以外，和大家都不一樣",
           "→ 古怪的、行為異常的！"],
    en=["My eccentric uncle wears", "sunglasses even at night."],
    zh_sent="我那個古怪的叔叔連晚上都戴太陽眼鏡。",
    tip="口訣：跑出 (ec) 中心 (center) → 怪怪的",
    art=lambda c: f'''
<circle cx="380" cy="330" r="250" fill="#ffccbc"/>
<circle cx="380" cy="330" r="180" fill="#fff"/>
<circle cx="380" cy="330" r="110" fill="#ffccbc"/>
<circle cx="380" cy="330" r="45" fill="{c}"/>
<!-- crowd in center: plain dots -->
<circle cx="350" cy="320" r="16" fill="#90a4ae"/><circle cx="395" cy="310" r="16" fill="#90a4ae"/><circle cx="375" cy="355" r="16" fill="#90a4ae"/><circle cx="410" cy="350" r="16" fill="#90a4ae"/>
<text x="380" y="440" font-size="30" text-anchor="middle" fill="#777">center 中心</text>
<!-- odd guy outside -->
<path d="M560 330 Q700 300 760 360" stroke="{c}" stroke-width="8" fill="none" stroke-dasharray="14 10"/>
<path d="M745 340 l25 25 l-35 8" fill="{c}"/>
{kid(860, 330, 1.0, "#ab47bc", "smile")}
<rect x="805" y="305" width="45" height="28" rx="8" fill="#212121"/><rect x="870" y="305" width="45" height="28" rx="8" fill="#212121"/>
<path d="M820 270 L860 180 L900 270 Z" fill="#43a047"/><circle cx="860" cy="178" r="14" fill="#ffeb3b"/>
<text x="860" y="140" font-size="40" font-weight="900" fill="{c}" text-anchor="middle">ec- 出去</text>
''')

# ===== Day 2：個性 (2) =====
add(id="obstinate", day=2, phon="/ˈɑb.stə.nɪt/", pos="adj.", zh="固執的、頑固的", tag="字根拆解",
    lines=["ob- = 對著、反抗　stin = 站（stand）",
           "擋在你面前「站著」怎麼拉都不動，",
           "→ 固執的、頑固的！"],
    en=["The obstinate boy refused to apologize,", "even though he was wrong."],
    zh_sent="那個固執的男孩明明錯了卻拒絕道歉。",
    tip="口訣：對著 (ob) 站 (stin) 死不動",
    art=lambda c: f'''
<rect x="60" y="560" width="960" height="40" fill="#a1887f"/>
<!-- donkey -->
<ellipse cx="640" cy="400" rx="190" ry="110" fill="#9e9e9e"/>
<path d="M500 480 l-30 90 M560 495 l-10 80 M720 495 l10 80 M790 480 l40 90" stroke="#757575" stroke-width="26" stroke-linecap="round"/>
<path d="M790 330 Q860 230 900 250 Q950 290 900 360 Q860 390 800 380 Z" fill="#9e9e9e"/>
<path d="M860 245 l-10 -70 l30 60 M890 255 l20 -70 l5 75" fill="#757575" stroke="#757575" stroke-width="8"/>
<circle cx="890" cy="290" r="9" fill="#333"/>
<path d="M870 330 l40 -5" stroke="#333" stroke-width="6" stroke-linecap="round"/>
<path d="M455 390 q-30 30 -10 70" stroke="#757575" stroke-width="12" fill="none"/>
<!-- rope & kid pulling -->
<path d="M905 330 Q980 360 1000 420" stroke="#8d6e63" stroke-width="8" fill="none"/>
<path d="M300 380 L470 395" stroke="#8d6e63" stroke-width="8"/>
{kid(230, 330, 0.95, "#42a5f5", "o")}
<path d="M260 420 L300 385" stroke="#42a5f5" stroke-width="22" stroke-linecap="round"/>
<path d="M150 320 q-15 25 0 40" stroke="#4fc3f7" stroke-width="6" fill="none"/>
{bubble(640, 170, 300, 80, "我就是不動！", c)}
{label(110, 110, "ob + stin", "對著＋站", c)}
''')

add(id="skeptical", day=2, phon="/ˈskɛp.tɪ.kəl/", pos="adj.", zh="懷疑的、存疑的", tag="字源記憶",
    lines=["skept 源自希臘文「仔細看」（和 scope 鏡同源）",
           "拿著放大鏡一看再看，",
           "不肯輕易相信 → 懷疑的！"],
    en=["Mom was skeptical when I said I finished", "all my homework in ten minutes."],
    zh_sent="我說十分鐘就寫完功課時，媽媽一臉懷疑。",
    tip="口訣：skept = 拿放大鏡一直看 → 懷疑",
    art=lambda c: f'''
<!-- homework sheet -->
<rect x="560" y="140" width="330" height="420" rx="16" fill="#fff" stroke="#bdbdbd" stroke-width="5" transform="rotate(6 725 350)"/>
<text x="730" y="230" font-size="40" text-anchor="middle" fill="#333" font-weight="700" transform="rotate(6 725 350)">功課 ✔</text>
<path d="M610 290 h220 M610 340 h200 M610 390 h230 M610 440 h170" stroke="#e0e0e0" stroke-width="10" transform="rotate(6 725 350)"/>
<text x="730" y="520" font-size="34" text-anchor="middle" fill="#e53935" transform="rotate(6 725 350)">10 分鐘寫完！</text>
<!-- mom -->
<circle cx="300" cy="300" r="100" fill="#ffd8a8"/>
<path d="M200 290 Q200 170 300 175 Q400 170 400 290 Q380 220 300 225 Q220 220 200 290Z" fill="#5d4037"/>
<path d="M245 285 l40 8 M355 280 l-35 10" stroke="#333" stroke-width="8" stroke-linecap="round"/>
<circle cx="265" cy="310" r="9" fill="#333"/><circle cx="335" cy="310" r="9" fill="#333"/>
<path d="M275 360 h50" stroke="#333" stroke-width="7" stroke-linecap="round"/>
<rect x="220" y="400" width="160" height="170" rx="50" fill="#ec407a"/>
<!-- magnifier -->
<circle cx="500" cy="330" r="70" fill="#e1f5fe" fill-opacity=".6" stroke="{c}" stroke-width="14"/>
<path d="M450 385 L390 450" stroke="#5d4037" stroke-width="22" stroke-linecap="round"/>
<text x="120" y="130" font-size="80" font-weight="900" fill="{c}">？？</text>
''')

add(id="versatile", day=2, phon="/ˈvɝ.sə.təl/", pos="adj.", zh="多才多藝的、用途廣的", tag="字根拆解",
    lines=["vers = 轉（reverse 反轉、universe）",
           "-ile = 能…的 → 能轉向各種方向，",
           "什麼都會 → 多才多藝的！"],
    en=["A smartphone is a versatile tool:", "it is a camera, a map, and a dictionary."],
    zh_sent="智慧型手機用途很廣：它是相機、地圖，也是字典。",
    tip="口訣：轉 (vers) 一轉就換一種本領",
    art=lambda c: f'''
<circle cx="540" cy="320" r="250" fill="none" stroke="{c}" stroke-width="8" stroke-dasharray="20 14"/>
<path d="M770 210 l30 -40 l15 50" fill="{c}"/><path d="M310 430 l-30 40 l-15 -50" fill="{c}"/>
{kid(540, 290, 1.2, "#66bb6a", "smile")}
<!-- tools around -->
<g transform="translate(300,140)"><circle r="55" fill="#fff" stroke="#ff7043" stroke-width="6"/><path d="M-30 -10 h60 M0 -40 v70" stroke="#ff7043" stroke-width="6"/><circle r="30" fill="none" stroke="#ff7043" stroke-width="6"/></g>
<text x="300" y="235" font-size="30" text-anchor="middle" fill="#777">運動</text>
<g transform="translate(780,140)"><rect x="-40" y="-30" width="80" height="60" rx="10" fill="#42a5f5"/><circle r="18" fill="#fff"/></g>
<text x="880" y="150" font-size="30" text-anchor="middle" fill="#777">拍照</text>
<g transform="translate(260,520)"><path d="M-20 30 L-20 -40 L35 -55 L35 15" stroke="#7e57c2" stroke-width="8" fill="none"/><circle cx="-32" cy="30" r="16" fill="#7e57c2"/><circle cx="23" cy="15" r="16" fill="#7e57c2"/></g>
<text x="260" y="600" font-size="30" text-anchor="middle" fill="#777">音樂</text>
<g transform="translate(820,510)"><path d="M-40 40 L30 -30" stroke="#8d6e63" stroke-width="12" stroke-linecap="round"/><path d="M30 -30 l25 -25" stroke="#e53935" stroke-width="18" stroke-linecap="round"/></g>
<text x="820" y="600" font-size="30" text-anchor="middle" fill="#777">畫畫</text>
''')

# ===== Day 3：說話與感受 =====
add(id="eloquent", day=3, phon="/ˈɛl.ə.kwənt/", pos="adj.", zh="雄辯的、有口才的", tag="字根拆解",
    lines=["e- = 出來　loqu = 說話（dialogue 也有 log）",
           "話一句句流暢地「說出來」，",
           "→ 有口才的、雄辯的！"],
    en=["Her eloquent speech won first prize", "in the English contest."],
    zh_sent="她那場有說服力的演講拿下英文比賽第一名。",
    tip="口訣：e (出) + loqu (說) → 說出好口才",
    art=lambda c: f'''
<!-- podium -->
<path d="M380 420 L700 420 L660 600 L420 600 Z" fill="#8d6e63"/>
<rect x="360" y="400" width="360" height="30" rx="10" fill="#6d4c41"/>
<circle cx="540" cy="395" r="10" fill="#333"/><path d="M540 395 l0 -40" stroke="#333" stroke-width="6"/>
{kid(540, 270, 1.1, c, "o")}
<!-- words flowing -->
<g font-weight="900" fill="{c}">
<text x="700" y="140" font-size="44">Ladies and</text>
<text x="760" y="200" font-size="40">gentlemen…</text>
<text x="80" y="160" font-size="44">e + loqu</text>
<text x="80" y="210" font-size="32" fill="#777" font-weight="400">出 ＋ 說</text>
</g>
<path d="M610 250 Q680 210 700 160" stroke="{c}" stroke-width="5" fill="none"/>
<!-- audience -->
<circle cx="160" cy="560" r="35" fill="#90a4ae"/><circle cx="240" cy="575" r="35" fill="#b0bec5"/>
<circle cx="840" cy="560" r="35" fill="#90a4ae"/><circle cx="920" cy="575" r="35" fill="#b0bec5"/>
<text x="200" y="480" font-size="40" font-weight="900" fill="#ff8f00">哇～</text>
<text x="830" y="480" font-size="40" font-weight="900" fill="#ff8f00">好棒！</text>
''')

add(id="vague", day=3, phon="/veɡ/", pos="adj.", zh="模糊的、含糊的", tag="字源記憶",
    lines=["vag = 遊蕩（vagabond 流浪漢）",
           "說話飄來飄去、到處流浪不落地，",
           "→ 含糊的、模糊的！"],
    en=["His answer was so vague that nobody", "knew whether he agreed or not."],
    zh_sent="他的回答太含糊，沒人知道他到底同不同意。",
    tip="口訣：話在霧裡流浪 (vag) → 模糊",
    art=lambda c: f'''
<!-- fog -->
<g fill="#cfd8dc" opacity=".9">
<ellipse cx="300" cy="300" rx="260" ry="120"/><ellipse cx="650" cy="260" rx="300" ry="140"/><ellipse cx="520" cy="420" rx="380" ry="120"/>
</g>
<g fill="#eceff1" opacity=".9"><ellipse cx="420" cy="340" rx="200" ry="80"/><ellipse cx="720" cy="380" rx="200" ry="70"/></g>
<!-- floating words -->
<g font-weight="700" fill="#78909c">
<text x="160" y="240" font-size="46" transform="rotate(-8 160 240)">大概吧…</text>
<text x="600" y="210" font-size="46" transform="rotate(6 600 210)">也許…</text>
<text x="330" y="380" font-size="46">好像是…</text>
<text x="700" y="420" font-size="40" transform="rotate(-5 700 420)">再說啦</text>
</g>
{kid(540, 520, 0.7, "#90a4ae", "flat")}
<text x="80" y="90" font-size="44" font-weight="900" fill="{c}">vag = 遊蕩</text>
''')

add(id="compassion", day=3, phon="/kəmˈpæʃ.ən/", pos="n.", zh="同情、憐憫", tag="字根拆解",
    lines=["com- = 一起　passion = 感受、受苦",
           "和別人「一起」感受他的痛，",
           "→ 同情、憐憫！"],
    en=["The nurse treated every patient", "with compassion."],
    zh_sent="那位護理師用同理心對待每一位病人。",
    tip="口訣：一起 (com) 感受 (passion) 痛",
    art=lambda c: f'''
<ellipse cx="540" cy="590" rx="320" ry="24" fill="#f8e1e7"/>
{kid(420, 330, 1.2, "#f06292", "smile")}
{kid(660, 360, 1.05, "#90a4ae", "sad")}
<path d="M600 345 q-6 20 0 30 q6 -10 0 -30z" fill="#4fc3f7"/>
<path d="M480 450 Q560 420 610 450" stroke="#f06292" stroke-width="28" fill="none" stroke-linecap="round"/>
<!-- hearts -->
<path d="M540 170 c-25 -40 -80 -10 -50 30 l50 45 l50 -45 c30 -40 -25 -70 -50 -30z" fill="#e91e63"/>
<path d="M380 120 c-12 -20 -40 -5 -25 15 l25 22 l25 -22 c15 -20 -12 -35 -25 -15z" fill="#f48fb1"/>
<path d="M720 110 c-12 -20 -40 -5 -25 15 l25 22 l25 -22 c15 -20 -12 -35 -25 -15z" fill="#f48fb1"/>
{label(110, 230, "com", "一起", c)}
{label(820, 260, "passion", "感受", c)}
''')

# ===== Day 4：危險 =====
add(id="predator", day=4, phon="/ˈprɛd.ə.tɚ/", pos="n.", zh="掠食者、捕食動物", tag="諧音記憶",
    lines=["predator 念起來像「撲來的」",
           "突然「撲」過來、把小動物抓走的，",
           "→ 掠食者！"],
    en=["The eagle is a predator that hunts", "small animals from the sky."],
    zh_sent="老鷹是從空中獵捕小動物的掠食者。",
    tip="口訣：撲來的 (predator) 就是掠食者",
    art=lambda c: f'''
<rect x="60" y="540" width="960" height="70" rx="20" fill="#c5e1a5"/>
<!-- lion pouncing -->
<g transform="translate(120,120) rotate(12 300 200)">
<ellipse cx="300" cy="230" rx="200" ry="95" fill="#ffb300"/>
<circle cx="520" cy="190" r="115" fill="#e65100"/>
<circle cx="520" cy="190" r="80" fill="#ffca28"/>
<circle cx="500" cy="175" r="10" fill="#333"/><circle cx="550" cy="175" r="10" fill="#333"/>
<path d="M495 220 q30 25 60 0" fill="#fff" stroke="#333" stroke-width="5"/>
<path d="M500 222 l6 14 l6 -12 M530 224 l6 14 l6 -12" fill="#fff" stroke="#333" stroke-width="3"/>
<path d="M420 300 l70 70 M450 290 l110 40 M180 300 l-60 80 M220 310 l-20 90" stroke="#ffa000" stroke-width="34" stroke-linecap="round"/>
<path d="M100 220 q-60 -40 -40 -110" stroke="#ffa000" stroke-width="16" fill="none"/>
</g>
<!-- rabbit -->
<ellipse cx="880" cy="520" rx="60" ry="45" fill="#fff" stroke="#bdbdbd" stroke-width="4"/>
<circle cx="920" cy="470" r="35" fill="#fff" stroke="#bdbdbd" stroke-width="4"/>
<ellipse cx="905" cy="410" rx="12" ry="40" fill="#fff" stroke="#bdbdbd" stroke-width="4"/><ellipse cx="935" cy="410" rx="12" ry="40" fill="#fff" stroke="#bdbdbd" stroke-width="4"/>
<circle cx="930" cy="468" r="6" fill="#333"/>
<text x="780" y="380" font-size="40" font-weight="900" fill="{c}">救命！</text>
{bubble(250, 70, 300, 80, "撲來的！", c, 42)}
''')

add(id="lethal", day=4, phon="/ˈli.θəl/", pos="adj.", zh="致命的、致死的", tag="諧音記憶",
    lines=["lethal 念起來像「立死喔」",
           "碰到就「立刻死掉」的東西，",
           "→ 致命的！"],
    en=["Some mushrooms in the forest are lethal,", "so never eat wild ones."],
    zh_sent="森林裡有些蘑菇是致命的，所以絕對別吃野生的。",
    tip="口訣：立死喔 (lethal) → 致命的",
    art=lambda c: f'''
<ellipse cx="540" cy="590" rx="330" ry="24" fill="#dcedc8"/>
<!-- mushrooms -->
<rect x="310" y="380" width="90" height="200" rx="30" fill="#fff8e1" stroke="#d7ccc8" stroke-width="5"/>
<path d="M170 400 Q355 120 540 400 Z" fill="#d32f2f"/>
<circle cx="290" cy="320" r="24" fill="#fff"/><circle cx="380" cy="270" r="20" fill="#fff"/><circle cx="430" cy="345" r="18" fill="#fff"/>
<rect x="650" y="440" width="70" height="140" rx="25" fill="#fff8e1" stroke="#d7ccc8" stroke-width="5"/>
<path d="M560 450 Q685 250 810 450 Z" fill="#7b1fa2"/>
<circle cx="660" cy="390" r="15" fill="#fff"/><circle cx="720" cy="360" r="13" fill="#fff"/>
<!-- skull sign -->
<rect x="820" y="140" width="10" height="200" fill="#8d6e63"/>
<rect x="740" y="80" width="170" height="130" rx="14" fill="#fff59d" stroke="#333" stroke-width="5"/>
<circle cx="825" cy="135" r="34" fill="#fff" stroke="#333" stroke-width="4"/>
<circle cx="812" cy="132" r="8" fill="#333"/><circle cx="838" cy="132" r="8" fill="#333"/>
<path d="M800 180 l50 -20 M800 160 l50 20" stroke="#333" stroke-width="6"/>
{bubble(250, 90, 300, 80, "立死喔！", c, 42)}
''')

add(id="vulnerable", day=4, phon="/ˈvʌl.nɚ.ə.bəl/", pos="adj.", zh="易受傷害的、脆弱的", tag="字根拆解",
    lines=["vulner = 傷口（拉丁文 vulnus）",
           "-able = 能…的 → 「能被弄傷」的，",
           "→ 易受傷害的、脆弱的！"],
    en=["Without its shell, a turtle is", "vulnerable to attack."],
    zh_sent="沒有殼的話，烏龜很容易受到攻擊。",
    tip="口訣：能 (able) 被弄出傷口 (vulner)",
    art=lambda c: f'''
<ellipse cx="540" cy="590" rx="330" ry="24" fill="#e0f2f1"/>
<!-- empty shell -->
<path d="M620 520 Q760 280 900 520 Z" fill="#6d9c3c"/>
<path d="M660 500 L760 340 L860 500 M700 450 h120" stroke="#4e7a26" stroke-width="8" fill="none"/>
<text x="760" y="575" font-size="30" text-anchor="middle" fill="#777">殼不見了</text>
<!-- naked turtle -->
<ellipse cx="330" cy="470" rx="140" ry="90" fill="#a5d6a7"/>
<circle cx="490" cy="420" r="60" fill="#a5d6a7"/>
<circle cx="505" cy="405" r="9" fill="#333"/>
<path d="M485 450 q15 -10 30 0" stroke="#333" stroke-width="5" fill="none"/>
<path d="M520 380 q-6 18 0 26 q6 -8 0 -26z" fill="#4fc3f7"/>
<path d="M230 540 l-20 40 M300 555 v40 M380 555 v40 M440 540 l20 40" stroke="#81c784" stroke-width="22" stroke-linecap="round"/>
<!-- bandage -->
<rect x="290" y="420" width="90" height="34" rx="12" fill="#ffcc80" transform="rotate(-20 335 437)"/>
<!-- bird threat -->
<path d="M180 160 q60 -50 120 0 q60 -50 120 0" stroke="#37474f" stroke-width="12" fill="none" stroke-linecap="round"/>
<text x="120" y="110" font-size="40" font-weight="900" fill="{c}">vulner = 傷口</text>
''')

# ===== Day 5：壞事怪事 =====
add(id="kidnap", day=5, phon="/ˈkɪd.næp/", pos="v.", zh="綁架、誘拐", tag="拆字記憶",
    lines=["kid = 小孩　nap = 小睡、午覺",
           "小孩在「睡午覺」時被人抱走，",
           "→ 綁架！"],
    en=["In the movie, the bad guys kidnap", "the scientist's daughter."],
    zh_sent="電影裡，壞人綁架了科學家的女兒。",
    tip="口訣：kid 睡 nap 時被抓走 → kidnap",
    art=lambda c: f'''
<!-- bed -->
<rect x="160" y="420" width="520" height="90" rx="20" fill="#90caf9"/>
<rect x="140" y="340" width="40" height="230" rx="12" fill="#8d6e63"/><rect x="660" y="380" width="40" height="190" rx="12" fill="#8d6e63"/>
<rect x="210" y="380" width="120" height="50" rx="20" fill="#fff"/>
{kid(280, 360, 0.8, "#ffb74d", "sleep")}
<rect x="320" y="400" width="320" height="50" rx="20" fill="#ffe082"/>
<text x="300" y="290" font-size="52" font-weight="900" fill="#90a4ae">Zzz</text>
<!-- shadowy hand -->
<path d="M1000 160 Q800 180 700 280" stroke="#424242" stroke-width="60" fill="none" stroke-linecap="round"/>
<path d="M690 300 l-60 -10 M690 300 l-55 20 M690 300 l-40 45 M695 300 l-10 55" stroke="#424242" stroke-width="20" stroke-linecap="round"/>
{label(180, 110, "kid", "小孩", c)}
{label(480, 110, "nap", "午覺", c)}
<text x="760" y="460" font-size="44" font-weight="900" fill="{c}">嘿嘿…</text>
''')

add(id="notorious", day=5, phon="/noˈtor.i.əs/", pos="adj.", zh="惡名昭彰的、聲名狼藉的", tag="字根拆解",
    lines=["not = 知道（notice 注意、note 筆記）",
           "壞事做太多，大家「都知道」他，",
           "→ 惡名昭彰的！"],
    en=["This corner is notorious for", "traffic jams during rush hour."],
    zh_sent="這個路口以尖峰時段塞車出名（惡名昭彰）。",
    tip="口訣：人人都知道 (not) 的壞名聲",
    art=lambda c: f'''
<!-- wanted poster -->
<rect x="330" y="40" width="420" height="520" rx="10" fill="#fff3c4" stroke="#8d6e63" stroke-width="8"/>
<text x="540" y="120" font-size="64" font-weight="900" text-anchor="middle" fill="#5d4037">WANTED</text>
<circle cx="540" cy="270" r="100" fill="#ffd8a8"/>
<path d="M440 250 h200" stroke="#212121" stroke-width="40"/>
<circle cx="505" cy="250" r="10" fill="#fff"/><circle cx="575" cy="250" r="10" fill="#fff"/>
<path d="M500 320 q40 -15 80 0" stroke="#333" stroke-width="7" fill="none"/>
<text x="540" y="440" font-size="40" font-weight="900" text-anchor="middle" fill="#c62828">大家都知道他！</text>
<text x="540" y="510" font-size="34" text-anchor="middle" fill="#5d4037">偷吃布丁慣犯</text>
<!-- pointing people -->
{kid(150, 380, 0.8, "#4db6ac", "o")}
<path d="M200 460 L300 420" stroke="#4db6ac" stroke-width="18" stroke-linecap="round"/>
{kid(930, 380, 0.8, "#ff8a65", "o")}
<path d="M880 460 L780 420" stroke="#ff8a65" stroke-width="18" stroke-linecap="round"/>
<text x="150" y="250" font-size="36" font-weight="900" fill="{c}" text-anchor="middle">是他！</text>
<text x="930" y="250" font-size="36" font-weight="900" fill="{c}" text-anchor="middle">我知道！</text>
''')

add(id="bizarre", day=5, phon="/bɪˈzɑr/", pos="adj.", zh="奇異的、怪誕的", tag="諧音記憶",
    lines=["bizarre 念起來像「比薩」",
           "比薩上放珍珠、香蕉、巧克力…",
           "怪到不行 → 奇異的、怪誕的！"],
    en=["Putting bananas on pizza sounds bizarre,", "but some people love it."],
    zh_sent="在比薩上放香蕉聽起來很怪，但有些人很愛。",
    tip="口訣：怪怪的比薩 (bizarre)",
    art=lambda c: f'''
<!-- pizza -->
<circle cx="540" cy="330" r="250" fill="#f9a825"/>
<circle cx="540" cy="330" r="220" fill="#ffe082"/>
<circle cx="540" cy="330" r="205" fill="#ef6c00" opacity=".25"/>
<!-- pearls -->
<g fill="#3e2723"><circle cx="430" cy="230" r="18"/><circle cx="470" cy="210" r="18"/><circle cx="455" cy="250" r="18"/><circle cx="640" cy="420" r="18"/><circle cx="670" cy="400" r="18"/><circle cx="610" cy="440" r="18"/></g>
<!-- bananas -->
<path d="M560 200 q90 20 110 100 q-30 -60 -110 -70z" fill="#fff176" stroke="#f9a825" stroke-width="4"/>
<path d="M380 380 q60 90 150 70 q-80 -10 -130 -90z" fill="#fff176" stroke="#f9a825" stroke-width="4"/>
<!-- chocolate drizzle -->
<path d="M380 300 q40 -30 80 0 t80 0 t80 0 t80 0" stroke="#4e342e" stroke-width="10" fill="none" stroke-linecap="round"/>
<!-- squid -->
<g transform="translate(560,330)"><ellipse rx="34" ry="44" fill="#ffccbc"/><path d="M-25 35 l-10 40 M-8 40 l-4 42 M8 40 l4 42 M25 35 l10 40" stroke="#ffab91" stroke-width="8"/><circle cx="-10" cy="0" r="5" fill="#333"/><circle cx="10" cy="0" r="5" fill="#333"/></g>
{bubble(870, 80, 220, 76, "比薩？！", c, 40)}
''')

# ===== Day 6：日常生活 =====
add(id="pedestrian", day=6, phon="/pəˈdɛs.tri.ən/", pos="n.", zh="行人", tag="字根拆解",
    lines=["ped = 腳（pedal 腳踏板）　-ian = 人",
           "用「腳」走路的「人」，",
           "→ 行人！"],
    en=["Drivers must stop and let", "pedestrians cross the street."],
    zh_sent="駕駛必須停車，讓行人過馬路。",
    tip="口訣：用腳 (ped) 走路的人 (ian)",
    art=lambda c: f'''
<rect x="60" y="300" width="960" height="300" fill="#616161"/>
<g fill="#fff">{''.join(f'<rect x="{x}" y="320" width="70" height="260"/>' for x in range(120, 1000, 130))}</g>
{kid(540, 200, 1.0, c, "smile")}
<path d="M510 300 l-30 90 M570 300 l40 80" stroke="{c}" stroke-width="26" stroke-linecap="round"/>
<!-- footprints -->
<g fill="#ffd54f"><ellipse cx="200" cy="200" rx="22" ry="34"/><ellipse cx="260" cy="150" rx="22" ry="34"/><ellipse cx="800" cy="160" rx="22" ry="34"/><ellipse cx="860" cy="210" rx="22" ry="34"/></g>
<!-- car -->
<rect x="820" y="420" width="190" height="80" rx="20" fill="#e53935"/>
<circle cx="860" cy="505" r="22" fill="#212121"/><circle cx="970" cy="505" r="22" fill="#212121"/>
<text x="915" y="472" font-size="34" font-weight="900" text-anchor="middle" fill="#fff">STOP</text>
{label(110, 80, "ped = 腳", "pedal 踏板", c)}
''')

add(id="tedious", day=6, phon="/ˈti.di.əs/", pos="adj.", zh="冗長乏味的、單調的", tag="諧音記憶",
    lines=["tedious 念起來像「踢地兒死」",
           "一直踢地板踢到快無聊死，",
           "→ 冗長乏味的！"],
    en=["Copying the same word fifty times", "is really tedious."],
    zh_sent="同一個字抄五十遍真的很無聊。",
    tip="口訣：踢地兒死 (tedious) → 無聊死了",
    art=lambda c: f'''
<rect x="60" y="560" width="960" height="40" fill="#bcaaa4"/>
<!-- clock -->
<circle cx="830" cy="170" r="110" fill="#fff" stroke="{c}" stroke-width="10"/>
<path d="M830 170 L830 95 M830 170 L885 200" stroke="#333" stroke-width="10" stroke-linecap="round"/>
<text x="830" y="330" font-size="34" font-weight="700" text-anchor="middle" fill="#777">還要好久…</text>
<!-- bored kid kicking -->
{kid(420, 260, 1.15, "#78909c", "flat")}
<path d="M380 250 h30 M440 250 h30" stroke="#333" stroke-width="6"/>
<path d="M390 420 l-20 130 M450 420 l90 100" stroke="#78909c" stroke-width="30" stroke-linecap="round"/>
<g stroke="#a1887f" stroke-width="5"><path d="M560 540 l20 -15 M570 560 l30 -5 M555 520 l10 -25"/></g>
<text x="620" y="500" font-size="40" font-weight="900" fill="{c}">踢…踢…</text>
<text x="120" y="130" font-size="50" font-weight="900" fill="#90a4ae">唉～</text>
''')

add(id="coincidence", day=6, phon="/koˈɪn.sə.dəns/", pos="n.", zh="巧合", tag="字根拆解",
    lines=["co- = 一起　in = 在上　cid = 落下",
           "兩件事剛好「一起落下」、同時發生，",
           "→ 巧合！"],
    en=["What a coincidence! We are wearing", "the same T-shirt today."],
    zh_sent="真巧！我們今天穿了一樣的 T 恤。",
    tip="口訣：一起 (co) 掉下來 (cid) → 巧合",
    art=lambda c: f'''
{kid(330, 300, 1.2, "#29b6f6", "o")}
{kid(750, 300, 1.2, "#29b6f6", "o")}
<text x="330" y="470" font-size="40" font-weight="900" text-anchor="middle" fill="#fff">★</text>
<text x="750" y="470" font-size="40" font-weight="900" text-anchor="middle" fill="#fff">★</text>
<!-- falling apples -->
<g><circle cx="330" cy="100" r="34" fill="#e53935"/><path d="M330 66 l6 -20" stroke="#5d4037" stroke-width="6"/></g>
<g><circle cx="750" cy="100" r="34" fill="#e53935"/><path d="M750 66 l6 -20" stroke="#5d4037" stroke-width="6"/></g>
<path d="M330 145 v40 M750 145 v40" stroke="#bdbdbd" stroke-width="6" stroke-dasharray="8 8"/>
{bubble(540, 560, 300, 80, "這麼巧！", c, 42)}
{label(520, 130, "co + cid", "一起＋落下", c, "middle")}
''')

# ===== Day 7：努力與心態 =====
add(id="persevere", day=7, phon="/ˌpɝ.səˈvɪr/", pos="v.", zh="堅持不懈、不屈不撓", tag="拆字記憶",
    lines=["per- = 徹底、一路到底　severe = 嚴厲、艱難",
           "再「艱難」也「一路撐到底」，",
           "→ 堅持不懈！"],
    en=["If you persevere, your English", "will improve step by step."],
    zh_sent="只要你堅持下去，英文會一步一步進步。",
    tip="口訣：per (到底) + severe (艱難) 也不放棄",
    art=lambda c: f'''
<path d="M60 600 L540 60 L1020 600 Z" fill="#b0bec5"/>
<path d="M440 172 L540 60 L640 172 L600 150 L560 180 L520 150 L480 180 Z" fill="#fff"/>
<rect x="535" y="10" width="8" height="70" fill="#5d4037"/><path d="M543 12 l60 20 l-60 20z" fill="{c}"/>
<!-- path zigzag -->
<path d="M200 590 L420 470 L300 380 L520 270 L470 200" stroke="#fff" stroke-width="10" fill="none" stroke-dasharray="18 12"/>
<!-- climber -->
{kid(420, 400, 0.8, c, "flat")}
<path d="M380 360 q-6 18 0 26" stroke="#4fc3f7" stroke-width="6" fill="none"/>
<!-- wind & rocks -->
<path d="M720 260 q60 -20 120 0 M740 300 q60 -20 120 0" stroke="#78909c" stroke-width="8" fill="none" stroke-linecap="round"/>
<text x="700" y="380" font-size="36" font-weight="900" fill="#455a64">severe 艱難</text>
<text x="100" y="140" font-size="44" font-weight="900" fill="{c}">per 到底！</text>
''')

add(id="spontaneous", day=7, phon="/spɑnˈte.ni.əs/", pos="adj.", zh="自發的、自然而然的", tag="字源記憶",
    lines=["spont 源自拉丁文 sponte「自己願意」",
           "沒有人叫，自己就主動做了，",
           "→ 自發的、自然而然的！"],
    en=["When the singer finished, the crowd", "broke into spontaneous applause."],
    zh_sent="歌手一唱完，觀眾自然而然地響起掌聲。",
    tip="口訣：spont = 自己願意 → 自發的",
    art=lambda c: f'''
<!-- stage -->
<rect x="340" y="40" width="400" height="260" rx="20" fill="#311b92"/>
<path d="M340 40 L420 300 M740 40 L660 300" stroke="#ffd54f" stroke-width="6" opacity=".5"/>
{kid(540, 150, 0.9, "#ffd54f", "smile")}
<g transform="translate(600,120)"><path d="M0 0 v60" stroke="#fff" stroke-width="6"/><circle cy="0" r="14" fill="#fff"/></g>
<!-- crowd clapping -->
{''.join(kid(x, 450, 0.75, col, "smile") for x, col in [(150,"#ef5350"),(330,"#66bb6a"),(540,"#42a5f5"),(750,"#ffa726"),(930,"#ab47bc")])}
<g font-size="36" font-weight="900" fill="{c}">
<text x="190" y="370">拍拍!</text><text x="580" y="370">拍拍!</text><text x="870" y="370">拍拍!</text>
</g>
{bubble(540, 590, 420, 60, "沒人叫，大家自己拍手", c, 30)}
''')

add(id="abundant", day=7, phon="/əˈbʌn.dənt/", pos="adj.", zh="豐富的、大量的", tag="趣味拆字",
    lines=["a + bun（小圓麵包）+ dant",
           "一籃滿到「溢出來」的小圓麵包，",
           "→ 豐富的、大量的！"],
    en=["Taiwan has abundant fruit,", "especially in summer."],
    zh_sent="台灣水果很豐富，尤其是在夏天。",
    tip="口訣：滿滿的 bun 麵包 → abundant",
    art=lambda c: f'''
<!-- basket -->
<path d="M240 340 L840 340 L770 590 L310 590 Z" fill="#a1887f"/>
<path d="M260 400 h560 M280 460 h520 M300 520 h480" stroke="#8d6e63" stroke-width="8"/>
<path d="M270 340 Q540 120 810 340" stroke="#8d6e63" stroke-width="18" fill="none"/>
<!-- buns overflowing -->
{''.join(f'<ellipse cx="{x}" cy="{y}" rx="62" ry="44" fill="#ffb74d" stroke="#e65100" stroke-width="4"/><path d="M{x-25} {y-10} q25 -15 50 0" stroke="#fff3e0" stroke-width="6" fill="none"/>' for x, y in [(330,320),(450,300),(570,290),(690,305),(800,330),(390,250),(510,230),(630,240),(750,260),(570,175)])}
<ellipse cx="180" cy="560" rx="62" ry="44" fill="#ffb74d" stroke="#e65100" stroke-width="4"/>
<ellipse cx="900" cy="560" rx="62" ry="44" fill="#ffb74d" stroke="#e65100" stroke-width="4"/>
{label(120, 120, "bun", "小圓麵包", c)}
<text x="760" y="110" font-size="40" font-weight="900" fill="{c}">滿出來了！</text>
''')

# ===== 第 8–17 天（2026-11 追加：30 個 Level 5–6 字，同字根盡量排同一天）=====
def germ(x, y, s=1.0, col="#7cb342"):
    spikes = "".join(f'<path d="M{x} {y} l{28*s*__import__("math").cos(a/6*3.1416):.1f} {28*s*__import__("math").sin(a/6*3.1416):.1f}" stroke="{col}" stroke-width="{6*s}" stroke-linecap="round"/>' for a in range(12))
    return f'{spikes}<circle cx="{x}" cy="{y}" r="{20*s}" fill="{col}"/><circle cx="{x-6*s}" cy="{y-4*s}" r="{4*s}" fill="#fff"/><circle cx="{x+6*s}" cy="{y-4*s}" r="{4*s}" fill="#fff"/>'

def arrow(x1, y1, x2, y2, c, w=8):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - 26 * math.cos(a - 0.5), y2 - 26 * math.sin(a - 0.5)
    hx2, hy2 = x2 - 26 * math.cos(a + 0.5), y2 - 26 * math.sin(a + 0.5)
    return f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/><path d="M{x2} {y2} L{hx1:.0f} {hy1:.0f} L{hx2:.0f} {hy2:.0f} Z" fill="{c}"/>'

def dog(x, y, s=1.0, col="#a1887f", mood="angry"):
    eyes = (f'<path d="M{x+40*s} {y-35*s} l22 8 M{x+80*s} {y-35*s} l-18 8" stroke="#333" stroke-width="6"/>' if mood == "angry" else '')
    return (f'<ellipse cx="{x}" cy="{y}" rx="{110*s}" ry="{60*s}" fill="{col}"/>'
            f'<circle cx="{x+70*s}" cy="{y-40*s}" r="{55*s}" fill="{col}"/>'
            f'<ellipse cx="{x+40*s}" cy="{y-85*s}" rx="{14*s}" ry="{28*s}" fill="#6d4c41"/><ellipse cx="{x+100*s}" cy="{y-85*s}" rx="{14*s}" ry="{28*s}" fill="#6d4c41"/>'
            f'{eyes}<circle cx="{x+52*s}" cy="{y-25*s}" r="{6*s}" fill="#333"/><circle cx="{x+88*s}" cy="{y-25*s}" r="{6*s}" fill="#333"/>'
            f'<path d="M{x+50*s} {y} l10 -10 l10 10 l10 -10 l10 10 l10 -10" stroke="#fff" stroke-width="5" fill="none"/>'
            f'<path d="M{x-80*s} {y+50*s} v{40*s} M{x-30*s} {y+55*s} v{40*s} M{x+30*s} {y+55*s} v{40*s} M{x+75*s} {y+50*s} v{40*s}" stroke="{col}" stroke-width="{20*s}" stroke-linecap="round"/>')

PALETTE.update({8: ("#5d4037", "#efebe9"), 9: ("#3949ab", "#e8eaf6"), 10: ("#00897b", "#e0f2f1"),
                11: ("#f4511e", "#fbe9e7"), 12: ("#43a047", "#e8f5e9"), 13: ("#8e24aa", "#f3e5f5"),
                14: ("#1e88e5", "#e3f2fd"), 15: ("#546e7a", "#eceff1"), 16: ("#d81b60", "#fce4ec"),
                17: ("#ef6c00", "#fff3e0")})

# --- Day 8：情緒與心態 ---
add(id="hostile", day=8, phon="/ˈhɑs.tl/", pos="adj.", zh="敵對的、不友善的", tag="字源記憶",
    lines=["host 在古拉丁文是「敵人、陌生人」",
           "（hostage 人質也是同一個字源）",
           "把陌生人當敵人看 → 敵對的、不友善的！"],
    tip="口訣：把客人 (host) 當敵人 → hostile",
    art=lambda c: f'''
<rect x="60" y="560" width="960" height="40" fill="#d7ccc8"/>
{dog(330, 440, 1.3, "#8d6e63")}
<text x="560" y="250" font-size="60" font-weight="900" fill="#c62828">Grrr!</text>
{kid(820, 330, 1.1, "#90a4ae", "o")}
<path d="M760 300 q-10 20 0 30" stroke="#4fc3f7" stroke-width="6" fill="none"/>
{bubble(820, 150, 260, 70, "我是客人…", "#546e7a", 32)}
{label(100, 110, "host", "敵人／陌生人", c)}
''')

add(id="gloomy", day=8, phon="/ˈɡlu.mi/", pos="adj.", zh="陰暗的、憂鬱的", tag="諧音記憶",
    lines=["gloomy 念起來像「咕嚕咪」",
           "烏雲下，一隻悶悶不樂、咕嚕咕嚕的貓咪，",
           "→ 陰暗的、憂鬱的！"],
    tip="口訣：烏雲下的咕嚕咪 → gloomy",
    art=lambda c: f'''
<rect x="60" y="0" width="960" height="620" rx="30" fill="#cfd8dc"/>
<g fill="#78909c"><ellipse cx="380" cy="120" rx="200" ry="80"/><ellipse cx="620" cy="100" rx="220" ry="90"/><ellipse cx="500" cy="160" rx="260" ry="70"/></g>
<g stroke="#90a4ae" stroke-width="6" stroke-linecap="round">{''.join(f'<path d="M{x} {230+(x%3)*20} l-14 40"/>' for x in range(300, 800, 60))}</g>
<!-- cat -->
<ellipse cx="540" cy="500" rx="140" ry="90" fill="#616161"/>
<circle cx="540" cy="390" r="80" fill="#616161"/>
<path d="M475 340 l-15 -60 l50 35 M605 340 l15 -60 l-50 35" fill="#616161" stroke="#616161" stroke-width="10"/>
<path d="M505 385 q12 10 24 0 M555 385 q12 10 24 0" stroke="#fff" stroke-width="6" fill="none"/>
<path d="M520 430 q20 -14 40 0" stroke="#fff" stroke-width="5" fill="none"/>
<path d="M500 400 q-6 18 0 26" stroke="#4fc3f7" stroke-width="6" fill="none"/>
<path d="M680 520 q90 -20 80 -110" stroke="#616161" stroke-width="22" fill="none" stroke-linecap="round"/>
{bubble(250, 500, 260, 72, "咕嚕咪…", c, 38)}
''')

add(id="vanity", day=8, phon="/ˈvæn.ə.ti/", pos="n.", zh="虛榮、自負", tag="字根拆解",
    lines=["van = 空的（vanish 消失、vain 徒勞）",
           "裡面空空的，只在乎外表好不好看，",
           "→ 虛榮！"],
    tip="口訣：內在空空 (van) 只愛照鏡子",
    art=lambda c: f'''
<!-- mirror -->
<ellipse cx="720" cy="300" rx="170" ry="230" fill="#e1f5fe" stroke="#ffb300" stroke-width="18"/>
<path d="M640 180 l60 -40 M660 230 l90 -60" stroke="#fff" stroke-width="12" stroke-linecap="round"/>
<rect x="705" y="530" width="30" height="80" fill="#ffb300"/>
{kid(380, 260, 1.3, "#ab47bc", "smile")}
<path d="M300 200 Q380 130 460 200" stroke="#5d4037" stroke-width="20" fill="none"/>
<!-- sparkles & empty thought -->
<text x="470" y="120" font-size="44" fill="#ffb300">✦</text><text x="220" y="160" font-size="34" fill="#ffb300">✦</text>
<g transform="translate(250,470)"><rect x="-90" y="-50" width="180" height="100" rx="20" fill="#fff" stroke="#bdbdbd" stroke-width="5" stroke-dasharray="12 10"/><text y="14" font-size="34" text-anchor="middle" fill="#9e9e9e">（空的）</text></g>
{label(110, 600, "van = 空的", "", c)}
''')

# --- Day 9：說話的聲音 ---
add(id="mumble", day=9, phon="/ˈmʌm.bl/", pos="v.", zh="咕噥、含糊地說", tag="拆字記憶",
    lines=["mum = 閉嘴不說（keep mum 保持沉默）",
           "嘴巴幾乎閉著，「嗯嗯嗯」地說話，",
           "→ 咕噥、含糊地說！"],
    tip="口訣：閉著嘴 (mum) 嗯嗯嗯 → mumble",
    art=lambda c: f'''
{kid(400, 280, 1.5, "#26a69a", "flat")}
<path d="M360 320 h80" stroke="#333" stroke-width="10" stroke-linecap="round"/>
<g font-weight="900" fill="#90a4ae">
<text x="560" y="230" font-size="52" opacity=".8">mm…</text>
<text x="640" y="320" font-size="44" opacity=".6">mm…</text>
<text x="700" y="400" font-size="36" opacity=".4">mm…</text>
</g>
{kid(860, 470, 0.8, "#ffa726", "o")}
<text x="830" y="350" font-size="48" font-weight="900" fill="{c}">蛤？</text>
{label(110, 110, "mum", "閉嘴不說", c)}
''')

add(id="grumble", day=9, phon="/ˈɡrʌm.bl/", pos="v.", zh="抱怨、發牢騷", tag="拆字記憶",
    lines=["gr = 狗生氣時「grrr」的低吼聲",
           "+ mumble（咕噥）→ 一邊 grrr 一邊碎碎念，",
           "→ 抱怨、發牢騷！"],
    tip="口訣：grrr＋咕噥 (mumble) → grumble",
    art=lambda c: f'''
<rect x="60" y="0" width="960" height="620" rx="30" fill="#e3f2fd"/>
<g fill="#fff">{''.join(f'<circle cx="{x}" cy="{y}" r="9"/>' for x, y in [(150,90),(260,180),(840,120),(930,260),(700,60),(420,80),(200,380),(900,450)])}</g>
{kid(540, 300, 1.4, "#5c6bc0", "flat")}
<path d="M470 230 l35 15 M610 230 l-35 15" stroke="#333" stroke-width="8" stroke-linecap="round"/>
<rect x="430" y="360" width="220" height="40" rx="20" fill="#ef5350"/>
<text x="700" y="230" font-size="60" font-weight="900" fill="{c}">grrr…</text>
{bubble(540, 560, 360, 70, "好冷喔，煩死了…", "#546e7a", 32)}
''')

add(id="exclaim", day=9, phon="/ɪkˈsklem/", pos="v.", zh="驚叫、呼喊", tag="字根拆解",
    lines=["ex- = 出來　claim = 喊叫（clamor 喧鬧）",
           "驚訝得大聲「喊出來」，",
           "→ 驚叫、呼喊！"],
    tip="口訣：喊 (claim) 出來 (ex) → exclaim",
    art=lambda c: f'''
<!-- gift -->
<rect x="600" y="330" width="260" height="230" rx="14" fill="#ef5350"/>
<rect x="715" y="330" width="30" height="230" fill="#ffeb3b"/>
<rect x="580" y="290" width="300" height="60" rx="12" fill="#e53935"/><rect x="715" y="290" width="30" height="60" fill="#ffeb3b"/>
<path d="M730 290 q-60 -80 -90 -20 q30 30 90 20 q60 -80 90 -20 q-30 30 -90 20" fill="#ffeb3b"/>
{kid(330, 300, 1.4, "#ffa726", "o")}
<path d="M250 380 l-60 -80 M410 380 l60 -80" stroke="#ffa726" stroke-width="28" stroke-linecap="round"/>
<text x="520" y="190" font-size="80" font-weight="900" fill="{c}">Wow!!</text>
{label(110, 110, "ex + claim", "出來＋喊", c)}
''')

# --- Day 10：spect = 看 ---
add(id="spectator", day=10, phon="/ˈspɛk.te.tɚ/", pos="n.", zh="觀眾、旁觀者", tag="字根拆解",
    lines=["spect = 看（inspect 檢查、respect 尊敬）",
           "-ator = 做…的人 → 在旁邊「看」的人，",
           "→ 觀眾、旁觀者！"],
    tip="口訣：看 (spect) 的人 (ator) → 觀眾",
    art=lambda c: f'''
<!-- stands -->
<rect x="60" y="300" width="960" height="320" fill="#b0bec5"/>
<path d="M60 380 h960 M60 460 h960 M60 540 h960" stroke="#90a4ae" stroke-width="6"/>
{''.join(f'<circle cx="{x}" cy="{y}" r="30" fill="{col}"/><path d="M{x-25} {y-30} l-15 -40 M{x+25} {y-30} l15 -40" stroke="{col}" stroke-width="12" stroke-linecap="round"/>' for x, y, col in [(150,350,"#ef5350"),(300,350,"#42a5f5"),(450,350,"#66bb6a"),(600,350,"#ffa726"),(750,350,"#ab47bc"),(900,350,"#26c6da"),(220,430,"#8d6e63"),(380,430,"#ec407a"),(530,430,"#5c6bc0"),(680,430,"#9ccc65"),(830,430,"#ff7043")])}
<!-- big eyes -->
<g transform="translate(540,150)"><ellipse rx="160" ry="80" fill="#fff" stroke="{c}" stroke-width="10"/><circle r="50" fill="{c}"/><circle r="22" fill="#212121"/><circle cx="-15" cy="-15" r="9" fill="#fff"/></g>
<text x="760" y="120" font-size="40" font-weight="900" fill="{c}">spect = 看</text>
''')

add(id="spectacle", day=10, phon="/ˈspɛk.tə.kl/", pos="n.", zh="壯觀的場面、奇觀", tag="字根拆解",
    lines=["spect = 看　-acle = 東西（像 miracle 奇蹟）",
           "非常值得「看」的東西（複數 spectacles 是眼鏡）",
           "→ 壯觀的場面、奇觀！"],
    tip="口訣：值得看 (spect) 的大場面",
    art=lambda c: f'''
<rect x="60" y="0" width="960" height="620" rx="30" fill="#1a237e"/>
{''.join(f'<g transform="translate({x},{y})">' + ''.join(f'<path d="M0 0 L{r*__import__("math").cos(a/8*6.283):.0f} {r*__import__("math").sin(a/8*6.283):.0f}" stroke="{col}" stroke-width="7" stroke-linecap="round"/>' for a in range(8)) + f'<circle r="12" fill="#fff"/></g>' for x, y, r, col in [(300,170,110,"#ffeb3b"),(620,130,90,"#ff4081"),(820,250,100,"#69f0ae"),(470,300,80,"#40c4ff")])}
<!-- glasses kid -->
{kid(540, 520, 0.8, "#ffa726", "o")}
<circle cx="524" cy="516" r="16" fill="none" stroke="#212121" stroke-width="5"/><circle cx="556" cy="516" r="16" fill="none" stroke="#212121" stroke-width="5"/>
<text x="120" y="590" font-size="38" font-weight="900" fill="#fff">spect + acle</text>
''')

add(id="perspective", day=10, phon="/pɚˈspɛk.tɪv/", pos="n.", zh="觀點、看法", tag="字根拆解",
    lines=["per- = 透過　spect = 看",
           "透過不同的角度「看」同一件事，",
           "→ 觀點、看法！"],
    tip="口訣：透過 (per) 角度看 (spect) → 觀點",
    art=lambda c: f'''
<!-- cylinder in center -->
<ellipse cx="540" cy="250" rx="90" ry="30" fill="#ffcc80" stroke="#ef6c00" stroke-width="5"/>
<path d="M450 250 v170 a90 30 0 0 0 180 0 v-170" fill="#ffb74d" stroke="#ef6c00" stroke-width="5"/>
<!-- kid left: sees circle from top; kid right: sees rectangle -->
{kid(180, 120, 0.8, "#42a5f5", "smile")}
{bubble(200, 260, 220, 70, "是圓形！", "#1e88e5", 34)}
{kid(900, 380, 0.8, "#ef5350", "smile")}
{bubble(880, 260, 220, 70, "是長方形！", "#e53935", 32)}
<path d="M230 170 Q350 160 450 230" stroke="#1e88e5" stroke-width="5" fill="none" stroke-dasharray="12 10"/>
<path d="M840 400 Q720 360 630 330" stroke="#e53935" stroke-width="5" fill="none" stroke-dasharray="12 10"/>
{label(110, 545, "per + spect", "透過＋看", c)}
''')

# --- Day 11：前後順序 ---
add(id="predecessor", day=11, phon="/ˈprɛd.ɪ.sɛs.ɚ/", pos="n.", zh="前任、前身", tag="字根拆解",
    lines=["pre- = 之前　decess = 離開（decease 去世）",
           "比你「先離開」這個位子的人，",
           "→ 前任！"],
    tip="口訣：之前 (pre) 離開 (decess) 的人",
    art=lambda c: f'''
<!-- desk -->
<rect x="380" y="380" width="320" height="30" rx="8" fill="#8d6e63"/><rect x="400" y="410" width="20" height="160" fill="#6d4c41"/><rect x="660" y="410" width="20" height="160" fill="#6d4c41"/>
<rect x="470" y="330" width="140" height="50" rx="6" fill="#90a4ae"/>
<!-- leaving person -->
{kid(180, 330, 0.95, "#78909c", "smile")}
<rect x="230" y="420" width="60" height="50" rx="8" fill="#a1887f"/>
{arrow(150, 560, 60, 560, "#78909c")}
<text x="120" y="210" font-size="36" font-weight="900" fill="#78909c">前任</text>
<!-- new person -->
{kid(880, 330, 0.95, c, "smile")}
<text x="840" y="210" font-size="36" font-weight="900" fill="{c}">新人</text>
{bubble(540, 140, 380, 76, "交給你囉，加油！", "#546e7a", 32)}
''')

add(id="successor", day=11, phon="/səkˈsɛs.ɚ/", pos="n.", zh="繼任者、接班人", tag="字根拆解",
    lines=["suc- = 在後面　cess = 走（process 過程）",
           "跟在後面「接著走」下去的人，",
           "→ 繼任者、接班人！"],
    tip="口訣：跟在後面 (suc) 走 (cess) 的人",
    art=lambda c: f'''
<!-- old king handing crown -->
{kid(300, 300, 1.2, "#8e24aa", "smile")}
<path d="M240 245 Q300 210 360 245" stroke="#eeeeee" stroke-width="18" fill="none"/>
<path d="M280 380 Q350 330 430 300" stroke="#8e24aa" stroke-width="24" fill="none" stroke-linecap="round"/>
<!-- crown floating -->
<path d="M440 260 L460 200 L490 240 L520 185 L550 240 L580 200 L600 260 Z" fill="#ffd54f" stroke="#ff8f00" stroke-width="5"/>
{kid(780, 330, 1.1, c, "o")}
<path d="M720 410 Q660 350 620 280" stroke="{c}" stroke-width="22" fill="none" stroke-linecap="round"/>
{arrow(380, 560, 700, 560, c)}
<text x="420" y="620" font-size="34" font-weight="900" fill="{c}">suc + cess：接著走</text>
''')

add(id="sequence", day=11, phon="/ˈsi.kwəns/", pos="n.", zh="順序、一連串", tag="字根拆解",
    lines=["sequ = 跟隨（consequence 後果、sequel 續集）",
           "一個「跟著」一個排好，",
           "→ 順序、一連串！"],
    tip="口訣：一個跟一個 (sequ) → 順序",
    art=lambda c: f'''
<rect x="60" y="460" width="960" height="140" rx="20" fill="#b3e5fc"/>
{''.join(f'<g transform="translate({x},{420+i*8}) scale({s})"><ellipse cx="0" cy="40" rx="60" ry="45" fill="#ffee58"/><circle cx="40" cy="-10" r="34" fill="#ffee58"/><path d="M68 -8 l30 6 l-30 8z" fill="#ff9800"/><circle cx="48" cy="-18" r="6" fill="#333"/><text x="-10" y="55" font-size="40" font-weight="900" fill="{c}" text-anchor="middle">{i}</text></g>' for i, (x, s) in enumerate([(820,1.5),(620,1.0),(460,1.0),(300,1.0),(140,1.0)], start=0) if i>0)}
<g transform="translate(820,370) scale(1.5)"><ellipse cx="0" cy="40" rx="60" ry="45" fill="#fff59d"/><circle cx="40" cy="-10" r="34" fill="#fff59d"/><path d="M68 -8 l30 6 l-30 8z" fill="#ff9800"/><circle cx="48" cy="-18" r="6" fill="#333"/></g>
{label(110, 110, "sequ = 跟隨", "一個跟一個", c)}
''')

# --- Day 12：健康 ---
add(id="immune", day=12, phon="/ɪˈmjun/", pos="adj.", zh="免疫的、有抵抗力的", tag="字根拆解",
    lines=["im- = 不　mune = 負擔、義務",
           "「不用承擔」→ 被免除了，",
           "病菌傷不到你 → 免疫的！"],
    tip="口訣：不用 (im) 承擔 (mune) → 免疫",
    art=lambda c: f'''
{kid(560, 330, 1.3, c, "smile")}
<!-- shield -->
<path d="M300 180 L440 140 L580 180 Q590 420 440 520 Q290 420 300 180 Z" fill="#e8f5e9" stroke="{c}" stroke-width="14" opacity=".95"/>
<path d="M380 320 l50 50 l90 -110" stroke="{c}" stroke-width="22" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
{germ(160, 200)}{germ(150, 420, 1.2)}{germ(240, 560, .8)}
<path d="M210 220 l60 0 M210 420 l60 0" stroke="#9e9e9e" stroke-width="6" stroke-dasharray="10 8"/>
{label(760, 130, "im + mune", "不用＋負擔", c)}
''')

add(id="contagious", day=12, phon="/kənˈte.dʒəs/", pos="adj.", zh="接觸傳染的、有感染力的", tag="字根拆解",
    lines=["con- = 一起　tag = 碰觸（contact 接觸）",
           "一「碰」到就「一起」中招，",
           "→ 接觸傳染的！"],
    tip="口訣：碰 (tag) 一下就一起 (con) 中",
    art=lambda c: f'''
{kid(240, 330, 1.1, "#ef5350", "o")}
<text x="150" y="190" font-size="44" font-weight="900" fill="#ef5350">哈啾！</text>
{germ(420, 290, .7)}{germ(500, 240, .6)}{germ(480, 360, .6)}{germ(580, 310, .5)}
{kid(760, 330, 1.0, "#90a4ae", "sad")}
{kid(930, 420, 0.8, "#90a4ae", "sad")}
<path d="M720 260 q-6 16 0 24" stroke="#4fc3f7" stroke-width="5" fill="none"/>
{label(620, 545, "con + tag", "一起＋碰觸", c)}
''')

add(id="prescribe", day=12, phon="/prɪˈskraɪb/", pos="v.", zh="開（藥）、處方", tag="字根拆解",
    lines=["pre- = 事先　scribe = 寫（describe 描述）",
           "醫生「事先寫」好你要吃的藥，",
           "→ 開藥方！"],
    tip="口訣：事先 (pre) 寫 (scribe) → 開藥",
    art=lambda c: f'''
<!-- doctor -->
{kid(300, 280, 1.3, "#eceff1", "smile")}
<path d="M240 330 q60 40 120 0" stroke="#90a4ae" stroke-width="8" fill="none"/>
<circle cx="300" cy="400" r="14" fill="#90a4ae"/>
<!-- paper -->
<rect x="520" y="150" width="340" height="400" rx="16" fill="#fff" stroke="#bdbdbd" stroke-width="6"/>
<text x="560" y="240" font-size="64" font-weight="900" fill="{c}">Rx</text>
<path d="M560 300 h250 M560 360 h220 M560 420 h240 M560 480 h150" stroke="#cfd8dc" stroke-width="10"/>
<path d="M800 520 l60 -200" stroke="#5d4037" stroke-width="16" stroke-linecap="round"/>
<!-- pills -->
<g transform="translate(160,500)"><rect x="-40" y="-18" width="80" height="36" rx="18" fill="#ef5350"/><rect x="0" y="-18" width="40" height="36" rx="0" fill="#fff"/></g>
<text x="560" y="610" font-size="34" font-weight="900" fill="{c}">pre + scribe</text>
''')

# --- Day 13：vert/vers = 轉 ---
add(id="divert", day=13, phon="/daɪˈvɝt/", pos="v.", zh="使轉向、轉移", tag="字根拆解",
    lines=["di- = 離開　vert = 轉（vertical 的親戚）",
           "「轉」個方向「離開」原本的路，",
           "→ 使轉向、轉移！"],
    tip="口訣：轉 (vert) 離 (di) 原路 → 轉向",
    art=lambda c: f'''
<path d="M60 420 Q400 420 540 420" stroke="#4fc3f7" stroke-width="90" fill="none"/>
<path d="M540 420 Q700 420 760 200 L760 0" stroke="#4fc3f7" stroke-width="90" fill="none"/>
<path d="M540 420 L1020 420" stroke="#b0bec5" stroke-width="90" fill="none" opacity=".6"/>
<!-- village blocked -->
<g transform="translate(900,520)"><rect x="-60" y="-50" width="120" height="80" fill="#ffccbc"/><path d="M-75 -50 L0 -110 L75 -50Z" fill="#e64a19"/></g>
<rect x="600" y="340" width="40" height="160" fill="#8d6e63"/>
{arrow(560, 300, 700, 120, c, 12)}
<text x="80" y="300" font-size="44" font-weight="900" fill="{c}">di + vert</text>
<text x="80" y="350" font-size="32" fill="#777">離開＋轉</text>
''')

add(id="convert", day=13, phon="/kənˈvɝt/", pos="v.", zh="轉變、改變", tag="字根拆解",
    lines=["con- = 完全　vert = 轉",
           "「整個轉」成另一個樣子，",
           "→ 轉變、改變！"],
    tip="口訣：整個 (con) 轉 (vert) → 改變",
    art=lambda c: f'''
<!-- garage -->
<g transform="translate(250,330)"><path d="M-170 -60 L0 -180 L170 -60Z" fill="#90a4ae"/><rect x="-150" y="-60" width="300" height="230" fill="#cfd8dc"/>
<g stroke="#90a4ae" stroke-width="8">{''.join(f'<path d="M-110 {y} h220"/>' for y in range(-20, 160, 30))}</g></g>
<text x="250" y="600" font-size="34" text-anchor="middle" fill="#777">車庫</text>
{arrow(450, 330, 620, 330, c, 14)}
<path d="M500 250 a60 60 0 1 1 90 0" stroke="{c}" stroke-width="8" fill="none"/>
<!-- room -->
<g transform="translate(830,330)"><path d="M-170 -60 L0 -180 L170 -60Z" fill="#ff8a65"/><rect x="-150" y="-60" width="300" height="230" fill="#fff3e0"/>
<rect x="-110" y="-20" width="90" height="80" fill="#81d4fa" stroke="#8d6e63" stroke-width="6"/><rect x="20" y="60" width="100" height="40" rx="10" fill="#ce93d8"/><rect x="20" y="40" width="30" height="30" rx="8" fill="#f8bbd0"/></g>
<text x="830" y="600" font-size="34" text-anchor="middle" fill="#777">房間</text>
''')

add(id="versus", day=13, phon="/ˈvɝ.səs/", pos="prep.", zh="對、對抗（縮寫 vs.）", tag="字根拆解",
    lines=["vers = 轉（reverse 反轉）",
           "兩隊「轉」過身來面對面，",
           "→ 對、對抗（比賽常寫 vs.）！"],
    tip="口訣：轉 (vers) 過身面對面 → vs.",
    art=lambda c: f'''
{kid(230, 300, 1.2, "#e53935", "flat")}
{kid(850, 300, 1.2, "#1e88e5", "flat")}
<path d="M180 280 l30 10 M280 280 l-30 10 M800 280 l30 10 M900 280 l-30 10" stroke="#333" stroke-width="7"/>
<circle cx="540" cy="300" r="110" fill="{c}"/>
<text x="540" y="335" font-size="96" font-weight="900" fill="#fff" text-anchor="middle">VS</text>
<path d="M120 560 h300 M660 560 h300" stroke="#bdbdbd" stroke-width="10"/>
''')

# --- Day 14：pel/puls = 推、驅使 ---
add(id="propel", day=14, phon="/prəˈpɛl/", pos="v.", zh="推進、推動", tag="字根拆解",
    lines=["pro- = 往前　pel = 推（propeller 螺旋槳）",
           "把東西「往前推」，",
           "→ 推進、推動！"],
    tip="口訣：往前 (pro) 推 (pel) → 推進",
    art=lambda c: f'''
<rect x="60" y="380" width="960" height="240" fill="#4fc3f7"/>
<path d="M60 380 q60 -20 120 0 t120 0 t120 0 t120 0 t120 0 t120 0 t120 0 t120 0" stroke="#e1f5fe" stroke-width="8" fill="none"/>
<!-- boat -->
<path d="M380 360 L820 360 L760 450 L430 450 Z" fill="#ef5350"/>
<rect x="520" y="270" width="160" height="90" rx="10" fill="#fff"/>
<!-- propeller -->
<g transform="translate(400,440)"><ellipse rx="18" ry="50" fill="#ffd54f" transform="rotate(30)"/><ellipse rx="18" ry="50" fill="#ffd54f" transform="rotate(-30)"/><circle r="10" fill="#616161"/></g>
<g stroke="#fff" stroke-width="6" stroke-linecap="round"><path d="M330 420 h-80 M320 450 h-120 M330 480 h-70"/></g>
{arrow(840, 300, 1000, 300, c, 12)}
{label(110, 120, "pro + pel", "往前＋推", c)}
''')

add(id="impulse", day=14, phon="/ˈɪm.pʌls/", pos="n.", zh="衝動、一時念頭", tag="字根拆解",
    lines=["im- = 往內　pulse = 推、跳動（脈搏）",
           "心裡突然「被推」了一下，",
           "→ 衝動、一時念頭！"],
    tip="口訣：心裡被推 (pulse) 一下 → 衝動",
    art=lambda c: f'''
<!-- shop window -->
<rect x="560" y="80" width="400" height="420" rx="16" fill="#fff" stroke="#bdbdbd" stroke-width="8"/>
<path d="M700 180 L820 180 L860 420 L660 420 Z" fill="#f48fb1"/><circle cx="760" cy="160" r="30" fill="#f8bbd0"/>
<text x="760" y="470" font-size="36" text-anchor="middle" fill="#e91e63" font-weight="900">SALE</text>
{kid(300, 300, 1.2, "#ffa726", "o")}
<!-- heart pulse -->
<path d="M300 420 c-25 -40 -80 -10 -50 30 l50 45 l50 -45 c30 -40 -25 -70 -50 -30z" fill="#e91e63"/>
<path d="M120 560 h100 l20 -40 l30 80 l30 -60 l20 20 h300" stroke="{c}" stroke-width="8" fill="none"/>
<text x="140" y="140" font-size="44" font-weight="900" fill="{c}">買！</text>
''')

add(id="compulsory", day=14, phon="/kəmˈpʌl.sə.ri/", pos="adj.", zh="強制的、必修的", tag="字根拆解",
    lines=["com- = 加強　puls = 驅使、推",
           "被用力「推著」一定要做，",
           "→ 強制的、必修的！"],
    tip="口訣：被大力推 (puls) 去做 → 強制",
    art=lambda c: f'''
<!-- big hand pushing kid to desk -->
<rect x="560" y="400" width="360" height="30" rx="8" fill="#8d6e63"/><rect x="580" y="430" width="20" height="150" fill="#6d4c41"/><rect x="880" y="430" width="20" height="150" fill="#6d4c41"/>
<rect x="640" y="340" width="200" height="60" rx="6" fill="#42a5f5"/><text x="740" y="382" font-size="34" text-anchor="middle" fill="#fff" font-weight="900">必修</text>
{kid(460, 330, 1.0, "#90a4ae", "o")}
<path d="M160 330 L360 360" stroke="#ffcc80" stroke-width="60" stroke-linecap="round"/>
<g fill="#ffcc80"><rect x="340" y="320" width="40" height="80" rx="18"/></g>
{arrow(400, 520, 560, 520, c, 12)}
{label(110, 140, "com + puls", "加強＋推", c)}
''')

# --- Day 15：一個人 ---
add(id="solitary", day=15, phon="/ˈsɑl.ə.tɛr.i/", pos="adj.", zh="獨自的、孤獨的", tag="字根拆解",
    lines=["sol = 單獨（solo 獨唱、sole 唯一的）",
           "只有「一個人」，",
           "→ 獨自的、孤獨的！"],
    tip="口訣：solo 一個人 → solitary",
    art=lambda c: f'''
<rect x="60" y="440" width="960" height="180" fill="#c5e1a5"/>
{''.join(f'<g transform="translate({x},{y})"><rect x="-12" y="0" width="24" height="120" fill="#6d4c41"/><path d="M-80 20 L0 -140 L80 20Z" fill="#558b2f"/></g>' for x, y in [(150,330),(300,300),(820,320),(950,340)])}
<path d="M540 620 Q520 520 560 440" stroke="#d7ccc8" stroke-width="60" fill="none"/>
{kid(550, 340, 0.9, c, "smile")}
<circle cx="760" cy="110" r="50" fill="#fff59d"/>
<text x="380" y="140" font-size="48" font-weight="900" fill="{c}">solo</text>
''')

add(id="anonymous", day=15, phon="/əˈnɑn.ə.məs/", pos="adj.", zh="匿名的、無名的", tag="字根拆解",
    lines=["an- = 沒有　onym = 名字（synonym 同義字）",
           "「沒有名字」的，",
           "→ 匿名的、無名的！"],
    tip="口訣：沒有 (an) 名字 (onym) → 匿名",
    art=lambda c: f'''
<rect x="300" y="260" width="320" height="280" rx="14" fill="#7e57c2"/>
<rect x="445" y="260" width="30" height="280" fill="#ffd54f"/><rect x="280" y="220" width="360" height="60" rx="12" fill="#673ab7"/><rect x="445" y="220" width="30" height="60" fill="#ffd54f"/>
<!-- card with ? -->
<g transform="rotate(10 760 300)"><rect x="660" y="200" width="220" height="150" rx="10" fill="#fff" stroke="#bdbdbd" stroke-width="5"/>
<text x="770" y="250" font-size="28" text-anchor="middle" fill="#777">From:</text>
<text x="770" y="320" font-size="70" text-anchor="middle" font-weight="900" fill="{c}">？？</text></g>
{label(110, 120, "an + onym", "沒有＋名字", c)}
''')

add(id="alienate", day=15, phon="/ˈe.li.ə.net/", pos="v.", zh="使疏遠、離間", tag="拆字記憶",
    lines=["alien = 外人、外星人　-ate = 使…",
           "讓朋友覺得自己像「外星人」，",
           "→ 使疏遠、離間！"],
    tip="口訣：使 (ate) 朋友變外星人 (alien)",
    art=lambda c: f'''
<!-- alien kid alone -->
<g transform="translate(260,330)"><ellipse rx="80" ry="95" fill="#9ccc65"/><ellipse cx="-30" cy="-10" rx="22" ry="30" fill="#212121"/><ellipse cx="30" cy="-10" rx="22" ry="30" fill="#212121"/>
<path d="M-30 -90 l-20 -50 M30 -90 l20 -50" stroke="#9ccc65" stroke-width="8"/><circle cx="-50" cy="-140" r="12" fill="#9ccc65"/><circle cx="50" cy="-140" r="12" fill="#9ccc65"/>
<path d="M-20 50 q20 -12 40 0" stroke="#33691e" stroke-width="6" fill="none"/></g>
<!-- group far away -->
{kid(720, 350, 0.75, "#42a5f5", "smile")}{kid(830, 350, 0.75, "#ef5350", "smile")}{kid(940, 350, 0.75, "#ffa726", "smile")}
{arrow(470, 330, 620, 330, "#bdbdbd", 8)}
<path d="M470 300 L620 300" stroke="#bdbdbd" stroke-width="6" stroke-dasharray="12 10"/>
{bubble(260, 560, 360, 70, "大家都不理我…", c, 32)}
''')

# --- Day 16：想法與矛盾 ---
add(id="infer", day=16, phon="/ɪnˈfɝ/", pos="v.", zh="推論、推斷", tag="字根拆解",
    lines=["in- = 進來　fer = 帶（transfer 轉移）",
           "把看到的線索「帶進」腦袋裡想，",
           "→ 推論、推斷！"],
    tip="口訣：把線索帶 (fer) 進 (in) 腦袋",
    art=lambda c: f'''
<!-- detective -->
{kid(320, 300, 1.3, "#6d4c41", "smile")}
<path d="M230 240 L410 240 L380 200 L260 200 Z" fill="#5d4037"/><rect x="210" y="235" width="220" height="14" rx="6" fill="#4e342e"/>
<!-- magnifier -->
<circle cx="560" cy="300" r="70" fill="#e1f5fe" fill-opacity=".5" stroke="#5d4037" stroke-width="14"/>
<path d="M505 350 L450 410" stroke="#5d4037" stroke-width="20" stroke-linecap="round"/>
<!-- clue: smile face -->
<circle cx="820" cy="300" r="90" fill="#fff59d"/><circle cx="790" cy="280" r="10" fill="#333"/><circle cx="850" cy="280" r="10" fill="#333"/>
<path d="M780 330 q40 35 80 0" stroke="#333" stroke-width="8" fill="none"/>
{bubble(560, 560, 400, 70, "他在笑 → 他很開心！", c, 30)}
''')

add(id="paradox", day=16, phon="/ˈpær.ə.dɑks/", pos="n.", zh="悖論、矛盾的事物", tag="字根拆解",
    lines=["para- = 違反　dox = 意見（orthodox 正統）",
           "違反一般想法，卻好像又是真的，",
           "→ 悖論、矛盾的事物！"],
    tip="口訣：違反 (para) 常理的意見 (dox)",
    art=lambda c: f'''
<!-- scale: small heavier -->
<path d="M540 160 L540 560" stroke="#8d6e63" stroke-width="16"/>
<rect x="440" y="560" width="200" height="30" rx="10" fill="#8d6e63"/>
<path d="M240 300 L840 180" stroke="#6d4c41" stroke-width="12"/>
<path d="M240 300 l-60 120 h120 z" fill="none" stroke="#6d4c41" stroke-width="5"/>
<path d="M840 180 l-60 120 h120 z" fill="none" stroke="#6d4c41" stroke-width="5"/>
<rect x="200" y="380" width="80" height="40" fill="{c}"/><text x="240" y="460" font-size="34" text-anchor="middle" font-weight="900" fill="{c}">少</text>
{''.join(f'<rect x="{x}" y="{y}" width="50" height="30" fill="#bdbdbd"/>' for x, y in [(790,270),(845,270),(815,240)])}<text x="840" y="350" font-size="34" text-anchor="middle" font-weight="900" fill="#9e9e9e">多</text>
{bubble(540, 80, 360, 80, "少反而比較多？", c, 36)}
''')

add(id="contradict", day=16, phon="/ˌkɑn.trəˈdɪkt/", pos="v.", zh="與…矛盾、反駁", tag="字根拆解",
    lines=["contra- = 相反　dict = 說（dictionary 字典）",
           "說的和做的「相反」，",
           "→ 與…矛盾、反駁！"],
    tip="口訣：說 (dict) 相反 (contra) 的 → 矛盾",
    art=lambda c: f'''
<!-- sofa -->
<rect x="250" y="380" width="520" height="140" rx="40" fill="#7986cb"/><rect x="230" y="320" width="80" height="200" rx="30" fill="#5c6bc0"/><rect x="710" y="320" width="80" height="200" rx="30" fill="#5c6bc0"/>
{kid(510, 300, 1.1, "#ffa726", "smile")}
<!-- chips -->
<rect x="610" y="330" width="80" height="100" rx="10" fill="#ffeb3b" stroke="#f9a825" stroke-width="5"/>
{bubble(380, 120, 380, 90, "我們要多運動！", c, 38)}
<text x="830" y="200" font-size="70" font-weight="900" fill="#c62828">？！</text>
''')

# --- Day 17：生活 ---
add(id="trivial", day=17, phon="/ˈtrɪv.i.əl/", pos="adj.", zh="瑣碎的、不重要的", tag="字源記憶",
    lines=["tri- = 三　via = 路",
           "古羅馬人在「三岔路口」閒聊的小事，",
           "→ 瑣碎的、不重要的！"],
    tip="口訣：三 (tri) 岔路 (via) 的閒聊 → 瑣碎",
    art=lambda c: f'''
<path d="M540 620 L540 330 L200 60 M540 330 L880 60" stroke="#d7ccc8" stroke-width="110" fill="none" stroke-linejoin="round"/>
{kid(430, 380, 0.8, "#42a5f5", "smile")}{kid(650, 380, 0.8, "#ef5350", "smile")}
{bubble(300, 230, 300, 66, "今天吃什麼？", "#1e88e5", 30)}
{bubble(790, 230, 300, 66, "我襪子破了", "#e53935", 30)}
<text x="110" y="560" font-size="44" font-weight="900" fill="{c}">tri + via</text>
<text x="110" y="605" font-size="32" fill="#777">三＋路</text>
''')

add(id="inevitable", day=17, phon="/ɪnˈɛv.ə.tə.bl/", pos="adj.", zh="不可避免的、必然的", tag="字根拆解",
    lines=["in- = 不　evit = 避開　-able = 能…的",
           "「不能避開」的，",
           "→ 不可避免的、必然的！"],
    tip="口訣：不 (in) 能避開 (evit+able)",
    art=lambda c: f'''
<!-- seasons tree -->
<rect x="520" y="300" width="40" height="280" fill="#6d4c41"/>
<circle cx="540" cy="250" r="160" fill="#ffb74d"/>
<g fill="#ff7043">{''.join(f'<ellipse cx="{x}" cy="{y}" rx="16" ry="10" transform="rotate({r} {x} {y})"/>' for x, y, r in [(330,380,30),(260,480,-20),(780,420,40),(860,540,-30),(420,560,10)])}</g>
{kid(260, 450, 0.6, "#78909c", "o")}
<text x="680" y="120" font-size="40" font-weight="900" fill="{c}">秋天一定會來</text>
<text x="110" y="120" font-size="40" font-weight="900" fill="{c}">in + evit</text>
''')

add(id="commute", day=17, phon="/kəˈmjut/", pos="v.", zh="通勤", tag="字根拆解",
    lines=["com- = 來回　mute = 改變、移動",
           "每天在家和公司「來回移動」，",
           "→ 通勤！"],
    tip="口訣：每天來回 (com) 移動 (mute)",
    art=lambda c: f'''
<!-- home -->
<g transform="translate(160,320)"><path d="M-90 -20 L0 -100 L90 -20Z" fill="#ef5350"/><rect x="-70" y="-20" width="140" height="120" fill="#ffccbc"/><rect x="-20" y="40" width="40" height="60" fill="#8d6e63"/></g>
<!-- office -->
<g transform="translate(920,280)"><rect x="-70" y="-140" width="140" height="280" fill="#90a4ae"/>{''.join(f'<rect x="{x}" y="{y}" width="30" height="30" fill="#e3f2fd"/>' for x in (-50,0) for y in (-110,-60,-10,40))}</g>
<!-- train -->
<rect x="340" y="420" width="400" height="120" rx="30" fill="{c}"/>
{''.join(f'<rect x="{x}" y="445" width="60" height="45" rx="8" fill="#e3f2fd"/>' for x in (370,450,530,610))}
<circle cx="420" cy="550" r="22" fill="#424242"/><circle cx="660" cy="550" r="22" fill="#424242"/>
<path d="M60 580 h960" stroke="#757575" stroke-width="8"/>
{arrow(300, 230, 780, 230, c, 8)}{arrow(780, 290, 300, 290, "#9e9e9e", 8)}
''')


# ===== 第 18–27 天（2026-12 追加：30 個 Level 5–6 字）=====
PALETTE.update({18: ("#6d4c41", "#efebe9"), 19: ("#00838f", "#e0f7fa"), 20: ("#5e35b1", "#ede7f6"),
                21: ("#827717", "#f9fbe7"), 22: ("#e53935", "#ffebee"), 23: ("#fb8c00", "#fff3e0"),
                24: ("#039be5", "#e1f5fe"), 25: ("#7cb342", "#f1f8e9"), 26: ("#d81b60", "#fce4ec"),
                27: ("#3949ab", "#e8eaf6")})

def flower(x, y, s=1.0, petal="#f06292", wilt=False):
    if wilt:
        return (f'<path d="M{x} {y} Q{x+10*s} {y-80*s} {x+60*s} {y-110*s}" stroke="#8d6e63" stroke-width="{8*s}" fill="none"/>'
                f'<circle cx="{x+70*s}" cy="{y-95*s}" r="{22*s}" fill="#bcaaa4"/>')
    petals = ''.join(f'<ellipse cx="{x + 30*s*__import__("math").cos(a/5*6.283):.0f}" cy="{y-130*s + 30*s*__import__("math").sin(a/5*6.283):.0f}" rx="{20*s}" ry="{20*s}" fill="{petal}"/>' for a in range(5))
    return f'<path d="M{x} {y} V{y-110*s}" stroke="#43a047" stroke-width="{8*s}"/>{petals}<circle cx="{x}" cy="{y-130*s}" r="{16*s}" fill="#ffd54f"/>'

# --- Day 18：生與死（spire=呼吸、viv=活、mort=死）---
add(id="expire", day=18, phon="/ɪkˈspaɪr/", pos="v.", zh="到期、屆滿", tag="字根拆解",
    lines=["ex- = 出　spire = 呼吸（respire 呼吸）",
           "「呼出」最後一口氣 → 本來是斷氣，",
           "東西的期限「斷氣」了 → 到期、屆滿！"],
    tip="口訣：呼出 (ex+spire) 最後一口氣 → 到期",
    art=lambda c: f'''
<rect x="300" y="110" width="320" height="440" rx="20" fill="#1a237e"/>
<text x="460" y="200" font-size="40" font-weight="900" fill="#ffd54f" text-anchor="middle">PASSPORT</text>
<circle cx="460" cy="330" r="70" fill="none" stroke="#ffd54f" stroke-width="8"/>
<g transform="rotate(-15 600 360)"><rect x="470" y="320" width="300" height="90" rx="10" fill="none" stroke="#e53935" stroke-width="10"/>
<text x="620" y="382" font-size="48" font-weight="900" fill="#e53935" text-anchor="middle">EXPIRED</text></g>
<text x="760" y="200" font-size="40" font-weight="900" fill="#90a4ae">呼～</text>
{label(700, 520, "ex + spire", "出＋呼吸", c)}
''')

add(id="mortal", day=18, phon="/ˈmɔr.tl/", pos="adj./n.", zh="終將一死的；凡人", tag="字根拆解",
    lines=["mort = 死（mortgage 房貸也有 mort）",
           "-al = …的 → 「會死的」，",
           "→ 終將一死的；凡人！"],
    tip="口訣：mort＝死 → 人都是 mortal",
    art=lambda c: f'''
<!-- hourglass -->
<g transform="translate(540,320)">
<rect x="-130" y="-230" width="260" height="30" rx="10" fill="#8d6e63"/><rect x="-130" y="200" width="260" height="30" rx="10" fill="#8d6e63"/>
<path d="M-110 -200 L110 -200 L10 0 L110 200 L-110 200 L-10 0 Z" fill="#e3f2fd" stroke="#90a4ae" stroke-width="6"/>
<path d="M-60 -150 L60 -150 L10 -20 L-10 -20 Z" fill="#ffd54f"/>
<path d="M-100 200 L100 200 L0 110 Z" fill="#ffd54f"/>
<path d="M0 -10 V110" stroke="#ffd54f" stroke-width="5" stroke-dasharray="6 6"/></g>
{flower(180, 560, 1.2, wilt=True)}
{flower(880, 560, 1.2)}
{label(110, 110, "mort = 死", "", c)}
''')

add(id="revive", day=18, phon="/rɪˈvaɪv/", pos="v.", zh="使甦醒、復活、復興", tag="字根拆解",
    lines=["re- = 再　viv = 活（vivid 生動、survive 存活）",
           "讓它「再活」過來，",
           "→ 使甦醒、復活、復興！"],
    tip="口訣：再 (re) 活 (viv) 過來 → revive",
    art=lambda c: f'''
{flower(220, 560, 1.4, wilt=True)}
{arrow(380, 380, 640, 380, c, 12)}
<g transform="translate(470,250)"><rect x="-60" y="-30" width="100" height="70" rx="12" fill="#90a4ae"/><path d="M40 0 l60 -20" stroke="#90a4ae" stroke-width="14" stroke-linecap="round"/>
<g fill="#4fc3f7"><circle cx="110" cy="10" r="8"/><circle cx="125" cy="35" r="7"/><circle cx="105" cy="50" r="6"/></g></g>
{flower(820, 560, 1.6, "#ec407a")}
<text x="740" y="160" font-size="48" font-weight="900" fill="{c}">活了！</text>
{label(110, 110, "re + viv", "再＋活", c)}
''')

# --- Day 19：vis／spect = 看 ---
add(id="supervise", day=19, phon="/ˈsu.pɚ.vaɪz/", pos="v.", zh="監督、管理", tag="字根拆解",
    lines=["super- = 在上面　vise = 看（vision 視力）",
           "坐在「上面」往下「看」著大家，",
           "→ 監督、管理！"],
    tip="口訣：從上面 (super) 看 (vise) → 監督",
    art=lambda c: f'''
<!-- high chair teacher -->
<rect x="470" y="200" width="20" height="260" fill="#8d6e63"/><rect x="590" y="200" width="20" height="260" fill="#8d6e63"/><rect x="450" y="180" width="180" height="30" rx="8" fill="#6d4c41"/>
{kid(540, 90, 0.9, c, "smile")}
<path d="M500 80 h80" stroke="#212121" stroke-width="6"/>
{''.join(kid(x, 470, 0.6, col, "flat") for x, col in [(170,"#ef5350"),(330,"#66bb6a"),(750,"#ffa726"),(910,"#ab47bc")])}
{''.join(f'<rect x="{x-60}" y="530" width="120" height="16" rx="4" fill="#bcaaa4"/>' for x in (170,330,750,910))}
<path d="M560 130 L300 420 M560 130 L800 420" stroke="{c}" stroke-width="4" stroke-dasharray="10 10"/>
{label(110, 110, "super + vise", "上面＋看", c)}
''')

add(id="envision", day=19, phon="/ɪnˈvɪʒ.ən/", pos="v.", zh="展望、設想", tag="字根拆解",
    lines=["en- = 使、進入　vision = 看見、視野",
           "還沒發生，先在腦海裡「看見」它，",
           "→ 展望、設想！"],
    tip="口訣：在腦中看見 (vision) → envision",
    art=lambda c: f'''
{kid(260, 400, 1.2, "#42a5f5", "smile")}
<circle cx="380" cy="270" r="14" fill="#fff" stroke="{c}" stroke-width="4"/><circle cx="420" cy="220" r="22" fill="#fff" stroke="{c}" stroke-width="4"/>
<ellipse cx="700" cy="200" rx="280" ry="170" fill="#fff" stroke="{c}" stroke-width="6"/>
<!-- future city -->
<rect x="520" y="200" width="60" height="120" fill="#80cbc4"/><rect x="600" y="140" width="70" height="180" fill="#4db6ac"/><rect x="690" y="170" width="60" height="150" fill="#80cbc4"/><rect x="770" y="120" width="50" height="200" fill="#26a69a"/>
<circle cx="860" cy="130" r="30" fill="#fff176"/>
<path d="M520 320 h320" stroke="#66bb6a" stroke-width="10"/>
<g fill="#a5d6a7"><circle cx="560" cy="300" r="14"/><circle cx="740" cy="300" r="14"/></g>
{label(110, 110, "en + vision", "進入＋看見", c)}
''')

add(id="prospect", day=19, phon="/ˈprɑ.spɛkt/", pos="n.", zh="前景、可能性", tag="字根拆解",
    lines=["pro- = 向前　spect = 看（第 10 天的老朋友）",
           "「往前看」看到的未來，",
           "→ 前景、可能性！"],
    tip="口訣：往前 (pro) 看 (spect) → 前景",
    art=lambda c: f'''
<rect x="60" y="0" width="960" height="620" rx="30" fill="#fff8e1"/>
<circle cx="800" cy="360" r="110" fill="#ffb74d"/>
<rect x="60" y="360" width="960" height="260" fill="#aed581"/>
<path d="M60 360 Q300 300 540 360 T1020 360" fill="#9ccc65"/>
{kid(250, 330, 1.0, c, "smile")}
<!-- telescope -->
<path d="M300 300 L470 240" stroke="#5d4037" stroke-width="30" stroke-linecap="round"/><path d="M460 244 L520 222" stroke="#3e2723" stroke-width="40" stroke-linecap="round"/>
{arrow(560, 220, 690, 220, c, 8)}
{label(110, 110, "pro + spect", "向前＋看", c)}
''')

# --- Day 20：dict = 說、audi = 聽 ---
add(id="dictate", day=20, phon="/ˈdɪk.tet/", pos="v.", zh="口述、聽寫、支配", tag="字根拆解",
    lines=["dict = 說（dictionary 字典）　-ate = 做",
           "老師「說」出來，你照著寫，",
           "→ 口述、聽寫！"],
    tip="口訣：老師說 (dict)、我來寫 → 聽寫",
    art=lambda c: f'''
{kid(250, 260, 1.2, c, "o")}
{bubble(520, 120, 380, 76, "Number one: ...", c, 34)}
{kid(760, 380, 0.9, "#ffa726", "flat")}
<rect x="640" y="470" width="240" height="120" rx="10" fill="#fff" stroke="#bdbdbd" stroke-width="5"/>
<path d="M660 510 h160 M660 550 h120" stroke="#90a4ae" stroke-width="6"/>
<path d="M840 470 l40 -70" stroke="#5d4037" stroke-width="12" stroke-linecap="round"/>
{label(110, 560, "dict = 說", "", c)}
''')

add(id="verdict", day=20, phon="/ˈvɝ.dɪkt/", pos="n.", zh="判決、裁定", tag="字根拆解",
    lines=["ver = 真實（very 真的）　dict = 說",
           "法官最後「說出真相」，",
           "→ 判決、裁定！"],
    tip="口訣：說出 (dict) 真相 (ver) → 判決",
    art=lambda c: f'''
<!-- judge bench -->
<rect x="300" y="330" width="480" height="230" rx="10" fill="#8d6e63"/>
<rect x="280" y="310" width="520" height="40" rx="10" fill="#6d4c41"/>
{kid(540, 200, 1.1, "#212121", "flat")}
<path d="M480 150 Q540 100 600 150" stroke="#eeeeee" stroke-width="20" fill="none"/>
<!-- gavel -->
<g transform="rotate(-30 760 240)"><rect x="700" y="210" width="120" height="50" rx="10" fill="#a1887f"/><rect x="752" y="255" width="16" height="110" fill="#6d4c41"/></g>
<text x="820" y="200" font-size="40" font-weight="900" fill="{c}">叩！</text>
{bubble(540, 470, 300, 70, "判決是…", "#ffffff", 34)}
<rect x="390" y="435" width="300" height="70" rx="35" fill="{c}"/><text x="540" y="482" font-size="34" font-weight="900" fill="#fff" text-anchor="middle">判決是…</text>
{label(110, 110, "ver + dict", "真實＋說", c)}
''')

add(id="auditorium", day=20, phon="/ˌɔ.dəˈtɔr.i.əm/", pos="n.", zh="禮堂、觀眾席", tag="字根拆解",
    lines=["audi = 聽（audio 聲音、audience 聽眾）",
           "-torium = 場所 → 大家一起「聽」的地方，",
           "→ 禮堂、觀眾席！"],
    tip="口訣：聽 (audi) 的場所 (torium) → 禮堂",
    art=lambda c: f'''
<rect x="200" y="40" width="680" height="200" rx="20" fill="#4527a0"/>
<path d="M200 40 Q260 140 220 240 M880 40 Q820 140 860 240" stroke="#b71c1c" stroke-width="40" fill="none"/>
{kid(540, 140, 0.7, "#ffd54f", "o")}
<text x="620" y="110" font-size="40" fill="#fff">♪</text>
{''.join(f'<path d="M{100+i*6} {300+i*80} Q540 {260+i*80} {980-i*6} {300+i*80}" stroke="#bcaaa4" stroke-width="14" fill="none"/>' for i in range(4))}
{''.join(f'<circle cx="{x}" cy="{y}" r="22" fill="{col}"/>' for x, y, col in [(200,290,"#ef5350"),(330,280,"#42a5f5"),(460,275,"#66bb6a"),(620,275,"#ffa726"),(750,280,"#ab47bc"),(880,290,"#26c6da"),(260,370,"#8d6e63"),(420,355,"#ec407a"),(660,355,"#5c6bc0"),(820,370,"#9ccc65"),(350,445,"#ff7043"),(540,435,"#26a69a"),(730,445,"#7e57c2")])}
<text x="110" y="590" font-size="40" font-weight="900" fill="{c}">audi + torium</text>
''')

# --- Day 21：manu = 手、bene = 好 ---
add(id="manuscript", day=21, phon="/ˈmæn.jə.skrɪpt/", pos="n.", zh="手稿、原稿", tag="字根拆解",
    lines=["manu = 手（manual 手動的）　script = 寫",
           "作家用「手」「寫」出來的稿子，",
           "→ 手稿、原稿！"],
    tip="口訣：手 (manu) 寫 (script) 的稿 → 手稿",
    art=lambda c: f'''
<rect x="300" y="90" width="420" height="480" rx="12" fill="#fffde7" stroke="#d7ccc8" stroke-width="6"/>
{''.join(f'<path d="M340 {y} q40 -12 80 0 t80 0 t80 0 t80 0" stroke="#5d4037" stroke-width="5" fill="none"/>' for y in range(160, 470, 50))}
<!-- hand with pen -->
<path d="M760 420 L640 470" stroke="#ffcc80" stroke-width="56" stroke-linecap="round"/>
<path d="M650 470 L590 520" stroke="#37474f" stroke-width="14" stroke-linecap="round"/>
{label(725, 110, "manu + script", "手＋寫", c)}
''')

add(id="manipulate", day=21, phon="/məˈnɪp.jə.let/", pos="v.", zh="操縱、操控", tag="字根拆解",
    lines=["manu = 手（變成 mani）　pul = 拉",
           "用「手」在上面「拉」線，讓別人照你的意思動，",
           "→ 操縱、操控！"],
    tip="口訣：用手 (mani) 拉 (pul) 線 → 操縱",
    art=lambda c: f'''
<!-- hand controller -->
<path d="M380 80 h320" stroke="#8d6e63" stroke-width="20" stroke-linecap="round"/><path d="M540 40 v80" stroke="#8d6e63" stroke-width="20" stroke-linecap="round"/>
<path d="M480 20 L600 20" stroke="#ffcc80" stroke-width="50" stroke-linecap="round"/>
<!-- strings -->
<path d="M400 80 L440 330 M680 80 L640 330 M540 120 L540 200 M460 80 L470 480 M620 80 L610 480" stroke="#9e9e9e" stroke-width="3"/>
<!-- puppet -->
{kid(540, 260, 1.0, "#ef5350", "o")}
<path d="M490 330 L440 330 M590 330 L640 330" stroke="#ef5350" stroke-width="22" stroke-linecap="round"/>
<path d="M510 420 L470 480 M570 420 L610 480" stroke="#ef5350" stroke-width="22" stroke-linecap="round"/>
{label(110, 560, "mani + pul", "手＋拉", c)}
''')

add(id="beneficial", day=21, phon="/ˌbɛn.əˈfɪʃ.əl/", pos="adj.", zh="有益的、有利的", tag="字根拆解",
    lines=["bene = 好（benefit 好處）　fic = 做",
           "-ial = …的 → 「做好事」的，",
           "→ 有益的、有利的！"],
    tip="口訣：做 (fic) 好事 (bene) → 有益的",
    art=lambda c: f'''
{kid(540, 280, 1.3, "#66bb6a", "smile")}
<path d="M440 360 L380 300 M640 360 L700 300" stroke="#66bb6a" stroke-width="28" stroke-linecap="round"/>
<path d="M540 140 c-30 -48 -96 -12 -60 36 l60 54 l60 -54 c36 -48 -30 -84 -60 -36z" fill="#e91e63"/>
<!-- veggies -->
<g transform="translate(200,500)"><path d="M0 0 L-30 -100 L30 -100 Z" fill="#ff7043"/><path d="M-10 -100 l-15 -40 M10 -100 l15 -40 M0 -100 v-45" stroke="#43a047" stroke-width="8"/></g>
<g transform="translate(870,480)"><circle r="55" fill="#43a047"/><circle cx="-30" cy="-20" r="35" fill="#66bb6a"/><circle cx="25" cy="-30" r="35" fill="#66bb6a"/><rect x="-10" y="40" width="20" height="60" fill="#a5d6a7"/></g>
{label(110, 110, "bene + fic", "好＋做", c)}
''')

# --- Day 22：tract = 拉、tain = 拿住 ---
add(id="distract", day=22, phon="/dɪˈstrækt/", pos="v.", zh="使分心、轉移注意", tag="字根拆解",
    lines=["dis- = 分開　tract = 拉（tractor 拖拉機）",
           "把你的注意力「拉開」，",
           "→ 使分心！"],
    tip="口訣：注意力被拉 (tract) 開 (dis) → 分心",
    art=lambda c: f'''
<rect x="200" y="420" width="420" height="24" rx="8" fill="#8d6e63"/>
<rect x="260" y="360" width="180" height="60" rx="6" fill="#42a5f5"/><text x="350" y="400" font-size="28" text-anchor="middle" fill="#fff">作業</text>
{kid(380, 260, 1.1, "#ffa726", "o")}
<!-- phone pulling -->
<rect x="760" y="150" width="140" height="240" rx="20" fill="#212121"/><rect x="775" y="175" width="110" height="180" rx="8" fill="#81d4fa"/>
<text x="830" y="280" font-size="60" text-anchor="middle">🎮</text>
<path d="M440 240 Q600 140 760 220" stroke="{c}" stroke-width="10" fill="none" stroke-dasharray="16 12"/>
{arrow(700, 200, 760, 225, c, 10)}
{label(110, 110, "dis + tract", "分開＋拉", c)}
''')

add(id="extract", day=22, phon="/ɪkˈstrækt/", pos="v./n.", zh="提取、拔出；萃取物", tag="字根拆解",
    lines=["ex- = 出　tract = 拉",
           "把東西從裡面「拉出來」，",
           "→ 提取、拔出（牙醫拔牙也用它）！"],
    tip="口訣：拉 (tract) 出來 (ex) → 提取、拔出",
    art=lambda c: f'''
<!-- big tooth -->
<path d="M420 160 Q420 80 500 90 Q540 110 580 90 Q660 80 660 160 Q660 260 620 320 L600 440 Q590 470 570 440 L540 330 L510 440 Q490 470 480 440 L460 320 Q420 260 420 160Z" fill="#fff" stroke="#bdbdbd" stroke-width="6"/>
<circle cx="500" cy="180" r="10" fill="#333"/><circle cx="580" cy="180" r="10" fill="#333"/><path d="M510 220 q30 20 60 0" stroke="#333" stroke-width="6" fill="none"/>
<!-- pliers -->
<path d="M560 60 L760 -20 M600 60 L800 10" stroke="#78909c" stroke-width="22" stroke-linecap="round" transform="translate(0,40)"/>
{arrow(540, 600, 540, 520, "#bdbdbd", 6)}
{arrow(820, 300, 820, 120, c, 12)}
<rect x="300" y="500" width="480" height="80" rx="30" fill="#f8bbd0"/>
{label(110, 110, "ex + tract", "出＋拉", c)}
''')

add(id="detain", day=22, phon="/dɪˈten/", pos="v.", zh="拘留、扣留、耽擱", tag="字根拆解",
    lines=["de- = 往下、留下　tain = 拿住（contain 包含）",
           "把人「拿住」不讓走，",
           "→ 拘留、扣留、耽擱！"],
    tip="口訣：拿住 (tain) 留下 (de) → 拘留、耽擱",
    art=lambda c: f'''
<rect x="60" y="60" width="300" height="200" rx="10" fill="#2e7d32"/><text x="210" y="175" font-size="40" fill="#fff" text-anchor="middle">放學了！</text>
{kid(560, 300, 1.1, "#42a5f5", "sad")}
{arrow(640, 350, 900, 350, "#bdbdbd", 10)}
<text x="760" y="320" font-size="30" fill="#9e9e9e">想回家…</text>
{kid(330, 360, 1.2, c, "flat")}
<path d="M400 420 Q460 400 500 370" stroke="{c}" stroke-width="24" fill="none" stroke-linecap="round"/>
{bubble(300, 560, 360, 66, "你先留下來！", c, 32)}
{label(700, 120, "de + tain", "留下＋拿住", c)}
''')

# --- Day 23：目標與堅持 ---
add(id="aspire", day=23, phon="/əˈspaɪr/", pos="v.", zh="渴望、立志", tag="字根拆解",
    lines=["a- = 朝向　spire = 呼吸（第 18 天 expire 的親戚）",
           "朝著夢想用力「呼吸」、喘著氣往上爬，",
           "→ 渴望、立志！"],
    tip="口訣：朝 (a) 夢想用力呼吸 (spire)",
    art=lambda c: f'''
<rect x="60" y="0" width="960" height="620" rx="30" fill="#1a237e"/>
<g fill="#fff">{''.join(f'<circle cx="{x}" cy="{y}" r="4"/>' for x, y in [(150,80),(260,200),(420,60),(880,90),(950,250),(700,160)])}</g>
<path d="M760 120 l20 45 l50 5 l-38 32 l12 48 l-44 -26 l-44 26 l12 -48 l-38 -32 l50 -5z" fill="#ffeb3b"/>
<!-- stairs -->
{''.join(f'<rect x="{200+i*110}" y="{520-i*70}" width="110" height="{100+i*70}" fill="#5c6bc0"/>' for i in range(5))}
{kid(450, 300, 0.8, "#ffa726", "o")}
<text x="510" y="250" font-size="34" fill="#fff">呼…呼…</text>
<text x="110" y="590" font-size="40" font-weight="900" fill="#fff">a + spire</text>
''')

add(id="sustain", day=23, phon="/səˈsten/", pos="v.", zh="維持、支撐", tag="字根拆解",
    lines=["sus- = 在下面　tain = 拿住、撐住",
           "從「下面」把東西「撐住」，",
           "→ 維持、支撐！"],
    tip="口訣：在下面 (sus) 撐住 (tain) → 維持",
    art=lambda c: f'''
<path d="M180 200 L540 60 L900 200 Z" fill="#ef5350"/>
<rect x="160" y="200" width="760" height="40" fill="#bdbdbd"/>
{''.join(f'<rect x="{x}" y="240" width="60" height="280" fill="#eeeeee" stroke="#bdbdbd" stroke-width="4"/>' for x in (230, 420, 610, 800))}
<rect x="160" y="520" width="760" height="40" fill="#bdbdbd"/>
{kid(540, 420, 0.7, c, "smile")}
<path d="M500 380 L470 300 M580 380 L610 300" stroke="{c}" stroke-width="16" stroke-linecap="round"/>
{label(110, 600, "sus + tain", "", c)}
''')

add(id="avert", day=23, phon="/əˈvɝt/", pos="v.", zh="避免、防止、轉移", tag="字根拆解",
    lines=["a- = 離開　vert = 轉（第 13 天 divert 的親戚）",
           "及時「轉開」，不撞上去，",
           "→ 避免、防止！"],
    tip="口訣：轉 (vert) 開 (a) → 避免災難",
    art=lambda c: f'''
<rect x="60" y="300" width="960" height="200" fill="#9e9e9e"/>
<path d="M60 400 h960" stroke="#fff" stroke-width="8" stroke-dasharray="40 30"/>
<!-- rock -->
<path d="M720 470 L760 360 L840 340 L900 380 L920 470 Z" fill="#6d4c41"/>
<!-- car swerving -->
<g transform="rotate(-25 480 430)"><rect x="380" y="390" width="200" height="80" rx="24" fill="{c}"/><rect x="420" y="360" width="110" height="40" rx="12" fill="#ffcc80"/>
<circle cx="420" cy="475" r="20" fill="#212121"/><circle cx="545" cy="475" r="20" fill="#212121"/></g>
<path d="M200 460 Q480 470 600 300" stroke="{c}" stroke-width="8" fill="none" stroke-dasharray="14 10"/>
{bubble(540, 140, 260, 70, "好險！", c, 40)}
{label(110, 110, "a + vert", "離開＋轉", c)}
''')

# --- Day 24：meter = 測量 ---
add(id="thermometer", day=24, phon="/θɚˈmɑ.mə.tɚ/", pos="n.", zh="溫度計、體溫計", tag="字根拆解",
    lines=["thermo = 熱（thermos 保溫瓶）　meter = 測量",
           "量「熱」的工具，",
           "→ 溫度計、體溫計！"],
    tip="口訣：量 (meter) 熱 (thermo) → 溫度計",
    art=lambda c: f'''
<rect x="490" y="60" width="100" height="420" rx="50" fill="#fff" stroke="#90a4ae" stroke-width="8"/>
<circle cx="540" cy="500" r="80" fill="#e53935"/>
<rect x="515" y="200" width="50" height="300" fill="#e53935"/>
{''.join(f'<path d="M590 {y} h30" stroke="#90a4ae" stroke-width="5"/>' for y in range(100, 460, 40))}
<text x="660" y="220" font-size="44" font-weight="900" fill="#e53935">38°C</text>
<text x="210" y="300" font-size="60" font-weight="900" fill="#ffa000">熱</text>
{label(110, 110, "thermo + meter", "熱＋測量", c)}
''')

add(id="diameter", day=24, phon="/daɪˈæm.ə.tɚ/", pos="n.", zh="直徑", tag="字根拆解",
    lines=["dia- = 穿過（dialogue 對話）　meter = 測量",
           "「穿過」圓心「量」過去的長度，",
           "→ 直徑！"],
    tip="口訣：穿過 (dia) 圓心量 (meter) → 直徑",
    art=lambda c: f'''
<circle cx="540" cy="310" r="230" fill="#fff59d" stroke="#f9a825" stroke-width="10"/>
<circle cx="540" cy="310" r="10" fill="#333"/>
{arrow(330, 310, 310, 310, c, 8)}{arrow(750, 310, 770, 310, c, 8)}
<path d="M320 310 H760" stroke="{c}" stroke-width="8"/>
<text x="540" y="290" font-size="40" font-weight="900" fill="{c}" text-anchor="middle">10 cm</text>
{label(110, 110, "dia + meter", "穿過＋量", c)}
''')

add(id="symmetry", day=24, phon="/ˈsɪm.ɪ.tri/", pos="n.", zh="對稱、勻稱", tag="字根拆解",
    lines=["sym- = 相同（sympathy 同感）　metry = 測量",
           "兩邊「量」起來都「一樣」，",
           "→ 對稱、勻稱！"],
    tip="口訣：兩邊量 (metry) 起來相同 (sym)",
    art=lambda c: f'''
<path d="M540 80 V560" stroke="{c}" stroke-width="5" stroke-dasharray="14 10"/>
<!-- butterfly -->
<g><ellipse cx="420" cy="230" rx="120" ry="100" fill="#ba68c8"/><ellipse cx="440" cy="420" rx="90" ry="80" fill="#ce93d8"/><circle cx="410" cy="230" r="34" fill="#fff59d"/>
<ellipse cx="660" cy="230" rx="120" ry="100" fill="#ba68c8"/><ellipse cx="640" cy="420" rx="90" ry="80" fill="#ce93d8"/><circle cx="670" cy="230" r="34" fill="#fff59d"/></g>
<rect x="525" y="150" width="30" height="340" rx="15" fill="#4e342e"/>
<path d="M530 150 Q500 90 470 80 M550 150 Q580 90 610 80" stroke="#4e342e" stroke-width="6" fill="none"/>
{label(110, 600, "sym + metry", "", c)}
''')

# --- Day 25：內外與透明 ---
add(id="exterior", day=25, phon="/ɪkˈstɪr.i.ɚ/", pos="n./adj.", zh="外部、外觀；外部的", tag="字根拆解",
    lines=["ex- = 外面（exit 出口）",
           "-terior = 「…的那一邊」→ 外面那一邊，",
           "→ 外部、外觀！"],
    tip="口訣：ex 在外面 → exterior 外部",
    art=lambda c: f'''
<g transform="translate(540,340)"><path d="M-260 -60 L0 -250 L260 -60Z" fill="#1e88e5"/><rect x="-220" y="-60" width="440" height="280" fill="#90caf9"/>
<rect x="-160" y="0" width="100" height="90" fill="#fff" stroke="#1565c0" stroke-width="6"/><rect x="60" y="0" width="100" height="90" fill="#fff" stroke="#1565c0" stroke-width="6"/>
<rect x="-40" y="100" width="80" height="120" fill="#5d4037"/></g>
{kid(140, 470, 0.7, c, "smile")}
<path d="M180 460 L280 420" stroke="{c}" stroke-width="12"/><rect x="270" y="400" width="40" height="40" fill="{c}"/>
<text x="680" y="110" font-size="40" font-weight="900" fill="{c}">外面漆成藍色</text>
''')

add(id="interior", day=25, phon="/ɪnˈtɪr.i.ɚ/", pos="n./adj.", zh="內部、室內；內部的", tag="字根拆解",
    lines=["in- = 裡面（inside）",
           "-terior = 「…的那一邊」→ 裡面那一邊，",
           "→ 內部、室內！（和 exterior 一對）"],
    tip="口訣：in 在裡面 → interior 室內",
    art=lambda c: f'''
<rect x="140" y="60" width="800" height="500" rx="20" fill="#fff3e0" stroke="#ffcc80" stroke-width="10"/>
<rect x="200" y="420" width="300" height="90" rx="30" fill="#7986cb"/><rect x="180" y="380" width="60" height="130" rx="20" fill="#5c6bc0"/><rect x="460" y="380" width="60" height="130" rx="20" fill="#5c6bc0"/>
<rect x="620" y="140" width="200" height="140" fill="#81d4fa" stroke="#8d6e63" stroke-width="8"/>
<rect x="640" y="380" width="160" height="20" fill="#8d6e63"/><rect x="700" y="400" width="20" height="110" fill="#8d6e63"/>
<circle cx="350" cy="200" r="40" fill="#fff59d"/><path d="M350 240 v120" stroke="#9e9e9e" stroke-width="6"/>
<text x="560" y="600" font-size="40" font-weight="900" fill="{c}" text-anchor="middle">裡面 in</text>
''')

add(id="transparent", day=25, phon="/trænsˈpɛr.ənt/", pos="adj.", zh="透明的、清澈的", tag="字根拆解",
    lines=["trans- = 穿過　parent ← par = 出現、看得見（appear）",
           "視線可以「穿過」它，一眼就「看得見」，",
           "→ 透明的、清澈的！"],
    tip="口訣：穿過 (trans) 就看得見 (par)",
    art=lambda c: f'''
<!-- glass tank -->
<rect x="270" y="140" width="540" height="400" rx="20" fill="#e1f5fe" fill-opacity=".6" stroke="#4fc3f7" stroke-width="8"/>
<path d="M270 220 h540" stroke="#4fc3f7" stroke-width="4"/>
<g transform="translate(470,370)"><ellipse rx="70" ry="40" fill="#ff7043"/><path d="M60 0 l50 -35 v70z" fill="#ff7043"/><circle cx="-35" cy="-8" r="8" fill="#333"/></g>
<g transform="translate(660,300) scale(.7)"><ellipse rx="70" ry="40" fill="#ffd54f"/><path d="M60 0 l50 -35 v70z" fill="#ffd54f"/><circle cx="-35" cy="-8" r="8" fill="#333"/></g>
{kid(140, 330, 0.7, c, "smile")}
<path d="M190 320 L470 370" stroke="{c}" stroke-width="4" stroke-dasharray="10 8"/>
{label(820, 110, "trans", "穿過", c)}
''')

# --- Day 26：身體與年紀 ---
add(id="pedal", day=26, phon="/ˈpɛd.l/", pos="n./v.", zh="踏板；踩踏板", tag="字根拆解",
    lines=["ped = 腳（第 6 天 pedestrian 的親戚）",
           "用「腳」踩的東西，",
           "→ 踏板；踩踏板！"],
    tip="口訣：用腳 (ped) 踩的 → pedal",
    art=lambda c: f'''
<!-- bicycle -->
<circle cx="300" cy="420" r="110" fill="none" stroke="#424242" stroke-width="14"/>
<circle cx="760" cy="420" r="110" fill="none" stroke="#424242" stroke-width="14"/>
<path d="M300 420 L480 420 L640 260 L400 260 Z M640 260 L760 420 M480 420 L420 230" stroke="{c}" stroke-width="14" fill="none" stroke-linejoin="round"/>
<path d="M380 220 h80 M620 230 l40 -40 h50" stroke="#424242" stroke-width="12" stroke-linecap="round"/>
<circle cx="480" cy="420" r="24" fill="#9e9e9e"/>
<rect x="500" y="470" width="80" height="20" rx="6" fill="#ffb300"/><path d="M480 420 L540 480" stroke="#9e9e9e" stroke-width="10"/>
<g transform="translate(560,520)"><ellipse rx="50" ry="22" fill="#5d4037"/></g>
{label(110, 110, "ped = 腳", "", c)}
''')

add(id="chronic", day=26, phon="/ˈkrɑ.nɪk/", pos="adj.", zh="慢性的、長期的", tag="字根拆解",
    lines=["chron = 時間（chronicle 編年史）",
           "拖了很長一段「時間」都沒好，",
           "→ 慢性的、長期的！"],
    tip="口訣：拖很久時間 (chron) → 慢性的",
    art=lambda c: f'''
<!-- calendar pages -->
{''.join(f'<g transform="translate({560+i*40},{120+i*20}) rotate({i*4})"><rect x="-130" y="0" width="260" height="300" rx="14" fill="#fff" stroke="#bdbdbd" stroke-width="5"/><rect x="-130" y="0" width="260" height="60" rx="14" fill="{c}"/><text x="0" y="40" font-size="30" text-anchor="middle" fill="#fff">{m}月</text></g>' for i, m in enumerate([1,2,3,4]))}
{kid(240, 330, 1.1, "#90a4ae", "sad")}
<rect x="220" y="410" width="50" height="22" rx="8" fill="#ffcc80" transform="rotate(-20 245 420)"/>
<text x="140" y="190" font-size="40" font-weight="900" fill="#78909c">還在痛…</text>
<text x="110" y="590" font-size="40" font-weight="900" fill="{c}">chron = 時間</text>
''')

add(id="juvenile", day=26, phon="/ˈdʒu.və.nl/", pos="adj./n.", zh="少年的、青少年的；少年", tag="字根拆解",
    lines=["juven = 年輕（junior 年紀較小的、rejuvenate 回春）",
           "跟「年輕人」有關的，",
           "→ 少年的、青少年的！"],
    tip="口訣：juven＝年輕 → 青少年的",
    art=lambda c: f'''
<!-- bookshelf YA -->
<rect x="140" y="420" width="800" height="24" fill="#8d6e63"/>
{''.join(f'<rect x="{x}" y="{y}" width="60" height="{420-y}" rx="6" fill="{col}"/>' for x, y, col in [(180,250,"#ef5350"),(250,270,"#42a5f5"),(320,240,"#66bb6a"),(390,280,"#ffa726"),(460,260,"#ab47bc")])}
{kid(720, 300, 0.9, "#26c6da", "smile")}{kid(860, 320, 0.8, "#ff7043", "smile")}
<rect x="640" y="140" width="300" height="70" rx="35" fill="{c}"/><text x="790" y="186" font-size="32" text-anchor="middle" fill="#fff" font-weight="900">青少年專區</text>
{label(110, 110, "juven", "年輕", c)}
''')

# --- Day 27：形狀與轉向 ---
add(id="conform", day=27, phon="/kənˈfɔrm/", pos="v.", zh="遵守、順應", tag="字根拆解",
    lines=["con- = 一起、相同　form = 形狀（uniform 制服）",
           "和大家變成「同一個形狀」，",
           "→ 遵守（規定）、順應！"],
    tip="口訣：和大家同 (con) 形狀 (form) → 遵守",
    art=lambda c: f'''
{''.join(kid(x, 300, 0.9, c, "smile") for x in (200, 380, 560, 740))}
{kid(900, 330, 0.9, "#ef5350", "o")}
<path d="M870 280 l60 -10" stroke="#333" stroke-width="5"/>
{''.join(f'<path d="M{x-30} 360 l30 30 l30 -30" stroke="#fff" stroke-width="8" fill="none"/>' for x in (200, 380, 560, 740))}
{arrow(900, 470, 900, 420, "#9e9e9e", 6)}
{bubble(780, 540, 360, 66, "我也換上制服吧", "#e53935", 30)}
{label(110, 110, "con + form", "相同＋形狀", c)}
''')

add(id="reverse", day=27, phon="/rɪˈvɝs/", pos="v./n.", zh="倒退、倒車、撤銷；反面", tag="字根拆解",
    lines=["re- = 往回　vers = 轉（versatile、versus 的親戚）",
           "「轉」個方向「往回」走，",
           "→ 倒退、倒車、撤銷！"],
    tip="口訣：往回 (re) 轉 (vers) → 倒車、撤銷",
    art=lambda c: f'''
<!-- garage -->
<g transform="translate(220,320)"><path d="M-160 -60 L0 -170 L160 -60Z" fill="#90a4ae"/><rect x="-140" y="-60" width="280" height="230" fill="#cfd8dc"/><rect x="-110" y="-10" width="220" height="180" fill="#455a64"/></g>
<!-- car backing in -->
<rect x="520" y="400" width="240" height="90" rx="26" fill="{c}"/><rect x="580" y="360" width="140" height="50" rx="14" fill="#ffcc80"/>
<circle cx="570" cy="495" r="24" fill="#212121"/><circle cx="710" cy="495" r="24" fill="#212121"/>
<rect x="500" y="420" width="20" height="30" fill="#fff59d"/>
{arrow(860, 300, 520, 300, c, 12)}
<text x="660" y="270" font-size="34" font-weight="900" fill="{c}" text-anchor="middle">R</text>
{label(700, 120, "re + vers", "往回＋轉", c)}
''')

add(id="subtle", day=27, phon="/ˈsʌt.l/", pos="adj.", zh="微妙的、不易察覺的", tag="趣味記憶",
    lines=["subtle 的 b 不發音（念 /ˈsʌtl/）",
           "連拼字都藏了一個看不見的 b，",
           "→ 微妙的、不易察覺的！"],
    tip="口訣：看不見的 b → 微妙的 subtle",
    art=lambda c: f'''
<!-- spot the difference -->
<rect x="120" y="120" width="380" height="380" rx="16" fill="#fff" stroke="#bdbdbd" stroke-width="6"/>
<rect x="580" y="120" width="380" height="380" rx="16" fill="#fff" stroke="#bdbdbd" stroke-width="6"/>
{kid(310, 300, 1.0, "#42a5f5", "smile")}
{kid(770, 300, 1.0, "#42a5f5", "smile")}
<circle cx="790" cy="270" r="4" fill="#333"/>
<circle cx="790" cy="270" r="26" fill="none" stroke="{c}" stroke-width="5" stroke-dasharray="6 6"/>
<text x="540" y="580" font-size="40" font-weight="900" fill="{c}" text-anchor="middle">哪裡不一樣？（只差一顆痣）</text>
<text x="110" y="90" font-size="48" font-weight="900" fill="{c}">su<tspan fill="#cfd8dc">b</tspan>tle</text>
''')


# ===== 範例（第一次做的 3 張） =====
add(id="ponder", day=0, phon="/ˈpɑn.dɚ/", pos="v.", zh="仔細考慮、沉思", tag="諧音記憶",
    lines=["ponder 念起來像「胖的」",
           "胖的人坐在椅子上一動也不動，",
           "托著下巴「沉思」：要不要吃宵夜？"],
    en=["She sat by the window to ponder whether", "she should study abroad."],
    zh_sent="她坐在窗邊，仔細考慮要不要出國唸書。",
    tip="口訣：胖的 (ponder) 人最愛沉思",
    art=lambda c: f'''
<ellipse cx="540" cy="600" rx="330" ry="30" fill="#f1e4d0"/>
<rect x="330" y="470" width="420" height="40" rx="14" fill="#a9744f"/>
<rect x="350" y="505" width="26" height="100" fill="#8a5a3a"/><rect x="704" y="505" width="26" height="100" fill="#8a5a3a"/>
<ellipse cx="540" cy="390" rx="185" ry="150" fill="#ffb74d"/>
<ellipse cx="540" cy="420" rx="110" ry="95" fill="#ffe0b2"/>
<circle cx="540" cy="185" r="105" fill="#ffd8a8"/>
<circle cx="490" cy="175" r="11" fill="#333"/><circle cx="590" cy="175" r="11" fill="#333"/>
<path d="M505 230 Q540 220 575 230" stroke="#333" stroke-width="7" fill="none" stroke-linecap="round"/>
<path d="M650 360 Q640 290 590 262" stroke="#ffd8a8" stroke-width="44" fill="none" stroke-linecap="round"/>
<circle cx="585" cy="262" r="30" fill="#ffd8a8"/>
<circle cx="700" cy="120" r="14" fill="#fff" stroke="{c}" stroke-width="4"/>
<circle cx="740" cy="80" r="22" fill="#fff" stroke="{c}" stroke-width="4"/>
<ellipse cx="870" cy="60" rx="140" ry="85" fill="#fff" stroke="{c}" stroke-width="5"/>
<text x="870" y="45" font-size="34" text-anchor="middle" fill="{c}" font-weight="700">要吃宵夜嗎…？</text>
<path d="M800 115 L860 115 L860 80 Z" fill="#ffcc80" stroke="#e65100" stroke-width="3"/><circle cx="852" cy="76" r="8" fill="#e53935"/>
<ellipse cx="910" cy="95" rx="26" ry="20" fill="#a1662f"/>
{label(200, 120, "胖的", "ponder", c)}
''')

add(id="dilemma", day=0, phon="/dəˈlɛm.ə/", pos="n.", zh="困境、進退兩難", tag="拆解＋諧音",
    lines=["di- = 二（two，像 dioxide 二氧化物）",
           "dilemma 念起來像「地雷嘛」",
           "兩條路都可能踩「地雷嘛」→ 兩難！"],
    en=["Choosing between the two universities", "put Amy in a real dilemma."],
    zh_sent="要在兩所大學中做選擇，讓 Amy 陷入兩難。",
    tip="口訣：二條路都是地雷嘛 → dilemma",
    art=lambda c: f'''
<path d="M540 600 L540 380 L230 120" stroke="#cfd8dc" stroke-width="90" fill="none" stroke-linejoin="round"/>
<path d="M540 380 L850 120" stroke="#cfd8dc" stroke-width="90" fill="none"/>
<g transform="translate(250,135)"><circle r="42" fill="#37474f"/><rect x="-6" y="-62" width="12" height="24" fill="#37474f"/><circle cx="0" cy="-66" r="9" fill="#ff5252"/><text y="14" font-size="36" text-anchor="middle" fill="#fff" font-weight="900">A</text></g>
<g transform="translate(830,135)"><circle r="42" fill="#37474f"/><rect x="-6" y="-62" width="12" height="24" fill="#37474f"/><circle cx="0" cy="-66" r="9" fill="#ff5252"/><text y="14" font-size="36" text-anchor="middle" fill="#fff" font-weight="900">B</text></g>
<text x="250" y="40" font-size="36" text-anchor="middle" fill="#c62828" font-weight="900">地雷？</text>
<text x="830" y="40" font-size="36" text-anchor="middle" fill="#c62828" font-weight="900">地雷？</text>
{kid(540, 430, 1.0, "#5c6bc0", "o")}
{label(140, 560, "di = 二", "兩條路", c)}
{label(780, 560, "lemma", "≈ 雷嘛", "#c62828")}
''')

add(id="hypocrite", day=0, phon="/ˈhɪp.ə.krɪt/", pos="n.", zh="偽君子、偽善者", tag="字根拆解",
    lines=["hypo- = 在…下面（hypodermic 皮下的）",
           "-crite ← 希臘文 hypokritēs「舞台演員」",
           "躲在「面具下面」演戲的人 → 偽君子！"],
    en=["He tells us not to use phones in class,", "but he is always on his own—what a hypocrite!"],
    zh_sent="他叫我們上課別滑手機，自己卻一直滑——真是偽君子！",
    tip="口訣：面具下 (hypo) 在演戲 (crite)",
    art=lambda c: f'''
<path d="M60 0 Q160 300 90 640 L60 640z" fill="#c62828"/>
<path d="M1020 0 Q920 300 990 640 L1020 640z" fill="#c62828"/>
<rect x="60" y="0" width="960" height="40" fill="#b71c1c"/>
<rect x="90" y="600" width="900" height="30" fill="#8d6e63"/>
<circle cx="610" cy="300" r="150" fill="#a5d6a7"/>
<path d="M650 230 l60 20 M760 230 l-50 20" stroke="#2e7d32" stroke-width="10" stroke-linecap="round"/>
<circle cx="690" cy="275" r="12" fill="#1b5e20"/><circle cx="735" cy="275" r="12" fill="#1b5e20"/>
<path d="M670 370 Q710 340 750 370" stroke="#1b5e20" stroke-width="9" fill="none" stroke-linecap="round"/>
<text x="800" y="170" font-size="34" fill="#2e7d32" font-weight="700">真面目</text>
<rect x="400" y="410" width="20" height="170" rx="10" fill="#8d6e63"/>
<ellipse cx="470" cy="300" rx="135" ry="150" fill="#fff8e1" stroke="#ffb300" stroke-width="8"/>
<path d="M410 270 Q430 245 450 270 M490 270 Q510 245 530 270" stroke="#333" stroke-width="9" fill="none" stroke-linecap="round"/>
<path d="M405 330 Q470 400 535 330" stroke="#333" stroke-width="9" fill="#ff8a80" stroke-linecap="round"/>
<text x="150" y="150" font-size="34" fill="#ff8f00" font-weight="700">假笑面具</text>
{label(160, 520, "hypo", "在…下面", c)}
{label(800, 520, "crite", "演戲的人", c)}
''')


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def card_svg(k):
    c, light = PALETTE[k["day"]]
    day_txt = f"第 {k['day']} 天" if k["day"] else "範例"
    method = "".join(f'<text x="90" y="{1005 + 56*i}" font-size="38" fill="#333">{esc(t)}</text>'
                     for i, t in enumerate(k["lines"]))
    en = "".join(f'<text x="90" y="{1230 + 50*i}" font-size="36" fill="#222" font-style="italic">{esc(t)}</text>'
                 for i, t in enumerate(k["en"]))
    zh_y = 1230 + 50 * len(k["en"]) + 10
    tw = 32 * (len(k["tag"]) + 1) + 40
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<rect width="{W}" height="{H}" fill="{light}"/>
<rect x="40" y="40" width="{W-80}" height="{H-80}" rx="48" fill="#fff" stroke="{c}" stroke-width="8"/>
<rect x="40" y="40" width="{W-80}" height="210" rx="48" fill="{c}"/>
<rect x="40" y="200" width="{W-80}" height="50" fill="{c}"/>
<text x="90" y="145" font-size="88" font-weight="900" fill="#fff">{k["id"]}</text>
<text x="90" y="215" font-size="34" fill="#fff">{esc(k["phon"])}　<tspan font-weight="700">{k["pos"]} {esc(k["zh"])}</tspan></text>
<rect x="{W-90-150}" y="78" width="150" height="50" rx="25" fill="#fff" fill-opacity=".25"/>
<text x="{W-90-75}" y="113" font-size="28" fill="#fff" text-anchor="middle" font-weight="700">{day_txt}</text>
<g transform="translate(0,270)">{k["art"](c)}</g>
<rect x="70" y="905" width="{tw}" height="56" rx="28" fill="{c}"/>
<text x="{70+tw/2}" y="945" font-size="32" font-weight="700" fill="#fff" text-anchor="middle">{k["tag"]}</text>
{method}
<line x1="90" y1="1150" x2="{W-90}" y2="1150" stroke="#ddd" stroke-width="3" stroke-dasharray="12 10"/>
<text x="90" y="1185" font-size="30" font-weight="700" fill="{c}">▍例句</text>
{en}
<text x="90" y="{zh_y}" font-size="34" fill="#666">{esc(k["zh_sent"])}</text>
<rect x="70" y="1380" width="{W-140}" height="84" rx="20" fill="{light}"/>
<text x="{W/2}" y="1435" font-size="34" font-weight="700" fill="{c}" text-anchor="middle">{esc(k["tip"])}</text>
</svg>'''


def wrap_en(s, width=44):
    words, lines, cur = s.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur: lines.append(cur)
    return lines


def use_vocab_examples():
    """例句以 data/vocab.json 為準（單字卡上的原例句，孩子已熟背），不用另寫的句子。"""
    vocab = json.load(open(os.path.join(ROOT, 'data', 'vocab.json'), encoding='utf-8'))
    by = {e['id']: e for e in vocab}
    for k in CARDS:
        e = by[k['id']]
        k['en'] = wrap_en(e['example'])
        k['zh_sent'] = e.get('example_zh', '')
        k['example_full'] = e['example']


def main():
    use_vocab_examples()
    os.makedirs(f"{OUT}/png", exist_ok=True)
    os.makedirs(f"{ROOT}/images/cards", exist_ok=True)
    os.makedirs(f"{OUT}/svg", exist_ok=True)
    for k in CARDS:
        svg = card_svg(k)
        sp, pp = f"{OUT}/svg/{k['id']}.svg", f"{OUT}/png/{k['id']}.png"
        open(sp, "w", encoding="utf-8").write(svg)
        subprocess.run(["rsvg-convert", "-o", pp, sp], check=True)
        im = Image.open(pp).convert("RGB")
        im.save(f"{ROOT}/images/cards/{k['id']}.webp", "WEBP", quality=82, method=6)
    # App 資料
    days = {}
    for k in CARDS:
        days.setdefault(k["day"], []).append(k["id"])
    data = {
        "version": 1,
        "title": "圖解記憶卡",
        "days": [{"day": d, "label": (f"第{d}天" if d else "範例"), "wordIds": ids}
                 for d, ids in sorted(days.items(), key=lambda x: (x[0] == 0, x[0]))],
        "cards": {k["id"]: {
            "img": f"./images/cards/{k['id']}.webp",
            "method": k["tag"],
            "mnemonic": "".join(k["lines"]),
            "lines": k["lines"],
            "tip": k["tip"],
            "example": k["example_full"],
            "example_zh": k["zh_sent"],
        } for k in CARDS},
    }
    json.dump(data, open(f"{ROOT}/data/picture_cards.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(CARDS), "cards")


if __name__ == "__main__":
    main()
