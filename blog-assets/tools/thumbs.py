#!/usr/bin/env python3
"""아인잉글리쉬 블로그 썸네일 생성기 (2026-11-28 개편판).

사용법:  python3 thumbs.py spec.json 출력폴더
spec.json의 각 글 "thumbnail"로 1200x1200 썸네일을 만든다(HTML/SVG를 Playwright로 렌더링).

thumbnail 필드
  layout  : "scene"(주제 장면 그림, 기본) | "versus"(표현 비교 타일) | "call"(화상수업 화면)
  palette : PALETTES 이름. 글마다, 그리고 전날 글과 다르게 고른다.
  kicker  : 제목 위 작은 줄 (예: "화상영어 롤플레이")
  title   : 큰 제목 두 줄 ["식당 예약 영어", "3단계로 끝내기"]
  hook    : 그림 위 스티커에 들어갈 짧은 영어 (선택)
  scene   : scene 레이아웃의 장면 이름 (SCENES 참고)
  words   : versus 레이아웃의 비교 타일 [{"w":"see","ko":"보이다","icon":"eye"}, ...]
  people  : call 레이아웃의 학생 표정·말풍선 {"student":"wow","bubble":"Could you say that again?"}
category(knowhow/tip)는 왼쪽 위 배지로만 구분하고, 배경색은 palette로 매번 바꾼다.
"""
import json, os, re, sys, html as H

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = 'file://' + os.path.join(HERE, 'fonts')

INK = '#16161D'
PALETTES = {
    'tomato':    dict(bg='#FF5B4F', dot='#FF7A70', acc='#FFE04A', deep='#B8231A', dark=False),
    'cobalt':    dict(bg='#2D5BFF', dot='#4A72FF', acc='#FFE04A', deep='#1A2F99', dark=True),
    'lilac':     dict(bg='#B7A3FF', dot='#C6B6FF', acc='#FFE04A', deep='#5B3FD6', dark=False),
    'sky':       dict(bg='#5EC3FF', dot='#7ACFFF', acc='#FF6F9C', deep='#1D6FB8', dark=False),
    'tangerine': dict(bg='#FF9A3D', dot='#FFAE60', acc='#1F2B7A', deep='#C25E0A', dark=False),
    'forest':    dict(bg='#1E8C5E', dot='#2B9C6C', acc='#FFD27A', deep='#0E5B3A', dark=True),
    'pink':      dict(bg='#FF8DB8', dot='#FFA3C6', acc='#2A2A80', deep='#D1457D', dark=False),
    'lemon':     dict(bg='#FFE15A', dot='#FFE97F', acc='#FF5B4F', deep='#D9A800', dark=False),
    'night':     dict(bg='#1D2040', dot='#2A2E57', acc='#FFE04A', deep='#0E1026', dark=True),
    'mint':      dict(bg='#4FDDB0', dot='#6EE5BF', acc='#2D2DA8', deep='#159A70', dark=False),
}
CAT = {'knowhow': ('화상영어 노하우', '#FFD60A', INK), 'tip': ('영어공부 꿀팁', '#3FDDA8', INK)}
SKIN = ['#FFDCC2', '#F6C9A4', '#E8B08A', '#C98E66']

def esc(s): return H.escape(s, quote=True)

# ---------------------------------------------------------------- 사람
def person(x, y, s, skin=SKIN[0], hair='#3B2416', style='short', shirt='#2F6FDE',
           face='smile', headset=False, glasses=False, hand=None, flip=False):
    """머리+어깨 캐릭터. (x,y)=왼쪽 위, s=폭(px). viewBox 200x230."""
    hs = {
        'short': '<path d="M44 92 C40 40 80 22 104 24 C140 26 164 52 158 96 C150 70 128 58 100 60 C76 60 56 70 44 92Z" fill="{h}"/>'
                 '<path d="M96 26 C104 8 124 10 122 22" fill="none" stroke="{h}" stroke-width="7" stroke-linecap="round"/>',
        'bob':   '<path d="M38 140 C26 70 56 28 100 28 C146 28 176 70 162 140 L146 140 C150 100 140 74 100 72 C62 72 52 100 54 140Z" fill="{h}"/>'
                 '<path d="M52 92 C60 56 90 48 118 52 C142 56 152 76 150 92 C130 74 92 72 52 92Z" fill="{h}"/>',
        'long':  '<path d="M34 196 C20 90 50 28 100 28 C150 28 182 90 166 196 L140 196 C148 120 140 76 100 74 C60 76 52 120 60 196Z" fill="{h}"/>'
                 '<path d="M52 94 C58 54 90 46 116 50 C144 54 152 76 150 94 C128 70 84 70 52 94Z" fill="{h}"/>',
        'bun':   '<circle cx="100" cy="20" r="22" fill="{h}"/>'
                 '<path d="M44 96 C42 44 76 30 100 30 C126 30 160 44 156 96 C146 70 124 62 100 62 C76 62 56 70 44 96Z" fill="{h}"/>',
        'curly': ''.join(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{{h}}"/>' for cx, cy, r in
                         [(60,70,26),(84,46,28),(116,44,28),(142,66,26),(156,96,18),(46,98,18),(100,56,22)]),
        'spiky': '<path d="M42 96 L50 52 L66 66 L76 30 L94 54 L110 24 L122 54 L142 34 L146 66 L160 58 L158 98 C144 72 122 62 100 62 C76 62 56 72 42 96Z" fill="{h}"/>',
    }[style].replace('{h}', hair)
    eyes = {
        'smile': '<path d="M70 112 Q78 102 86 112" fill="none" stroke="#2B1B12" stroke-width="6" stroke-linecap="round"/>'
                 '<path d="M114 112 Q122 102 130 112" fill="none" stroke="#2B1B12" stroke-width="6" stroke-linecap="round"/>',
        'wow':   '<ellipse cx="78" cy="110" rx="9" ry="12" fill="#2B1B12"/><ellipse cx="122" cy="110" rx="9" ry="12" fill="#2B1B12"/>'
                 '<circle cx="81" cy="105" r="3.5" fill="#fff"/><circle cx="125" cy="105" r="3.5" fill="#fff"/>',
        'think': '<ellipse cx="78" cy="112" rx="7" ry="9" fill="#2B1B12"/><ellipse cx="122" cy="112" rx="7" ry="9" fill="#2B1B12"/>'
                 '<path d="M64 96 Q74 86 88 90 M112 90 Q126 86 136 96" fill="none" stroke="#2B1B12" stroke-width="5" stroke-linecap="round"/>',
        'talk':  '<ellipse cx="78" cy="110" rx="7" ry="10" fill="#2B1B12"/><ellipse cx="122" cy="110" rx="7" ry="10" fill="#2B1B12"/>'
                 '<circle cx="80" cy="106" r="3" fill="#fff"/><circle cx="124" cy="106" r="3" fill="#fff"/>',
        'wink':  '<path d="M70 112 Q78 102 86 112" fill="none" stroke="#2B1B12" stroke-width="6" stroke-linecap="round"/>'
                 '<ellipse cx="122" cy="110" rx="7" ry="10" fill="#2B1B12"/>',
    }[face]
    mouth = {
        'smile': '<path d="M84 136 Q100 156 116 136 Z" fill="#8A2E25"/><path d="M90 144 Q100 152 110 144" fill="#FF8A8A"/>',
        'wow':   '<ellipse cx="100" cy="144" rx="10" ry="13" fill="#8A2E25"/>',
        'think': '<path d="M88 144 Q100 138 112 146" fill="none" stroke="#8A2E25" stroke-width="5" stroke-linecap="round"/>',
        'talk':  '<path d="M84 134 Q100 160 116 134 Z" fill="#8A2E25"/><path d="M92 146 Q100 152 108 146 Z" fill="#FF8A8A"/>',
        'wink':  '<path d="M84 136 Q100 156 116 136 Z" fill="#8A2E25"/>',
    }[face]
    extra = ''
    if glasses:
        extra += ('<g fill="none" stroke="#1B1B1B" stroke-width="4"><circle cx="78" cy="110" r="17"/>'
                  '<circle cx="122" cy="110" r="17"/><path d="M95 110 H105"/></g>')
    if headset:
        extra += ('<path d="M40 112 C36 40 164 40 160 112" fill="none" stroke="#1B1B1B" stroke-width="9"/>'
                  '<rect x="30" y="98" width="20" height="38" rx="9" fill="#1B1B1B"/>'
                  '<rect x="150" y="98" width="20" height="38" rx="9" fill="#1B1B1B"/>'
                  '<path d="M40 134 Q46 162 76 160" fill="none" stroke="#1B1B1B" stroke-width="5"/>'
                  '<circle cx="78" cy="160" r="6" fill="#1B1B1B"/>')
    arm = ''
    if hand == 'wave':
        arm = (f'<path d="M156 230 C170 200 176 170 178 150" stroke="{shirt}" stroke-width="30" stroke-linecap="round" fill="none"/>'
               f'<circle cx="180" cy="138" r="18" fill="{skin}"/>')
    elif hand == 'phone':
        arm = (f'<path d="M150 230 C168 206 170 176 156 146" stroke="{shirt}" stroke-width="30" stroke-linecap="round" fill="none"/>'
               '<rect x="140" y="88" width="34" height="62" rx="8" fill="#1B1B1B" transform="rotate(-12 157 119)"/>'
               f'<circle cx="152" cy="140" r="16" fill="{skin}"/>')
    elif hand == 'chin':
        arm = (f'<path d="M60 230 C70 200 84 182 96 172" stroke="{shirt}" stroke-width="28" stroke-linecap="round" fill="none"/>'
               f'<circle cx="100" cy="166" r="16" fill="{skin}"/>')
    tr = f' transform="translate(200 0) scale(-1 1)"' if flip else ''
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s*1.15:.0f}" viewBox="0 0 200 230" overflow="visible"><g{tr}>'
            f'<path d="M22 230 C22 186 58 168 100 168 C142 168 178 186 178 230Z" fill="{shirt}"/>'
            f'<path d="M80 168 Q100 190 120 168Z" fill="#fff"/>'
            f'<rect x="86" y="150" width="28" height="24" fill="{skin}"/>'
            + (hs if style in ('long', 'bob') else '') +
            f'<ellipse cx="100" cy="112" rx="58" ry="60" fill="{skin}"/>'
            f'<ellipse cx="62" cy="134" rx="10" ry="6" fill="#FF9AA2" opacity=".8"/><ellipse cx="138" cy="134" rx="10" ry="6" fill="#FF9AA2" opacity=".8"/>'
            + (hs if style not in ('long', 'bob') else
               '<path d="M44 100 C44 52 76 36 104 38 C134 40 158 58 156 100 C140 76 116 68 100 68 C80 68 60 78 44 100Z" fill="%s"/>' % hair)
            + eyes + mouth + extra + arm + '</g></svg>')

# ---------------------------------------------------------------- 소품
def phone_call(x, y, s, name, sub, acc):
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s*1.9:.0f}" viewBox="0 0 200 380">'
            '<rect x="6" y="6" width="188" height="368" rx="34" fill="#16161D"/>'
            '<rect x="18" y="22" width="164" height="336" rx="24" fill="#F7F4EE"/>'
            '<rect x="76" y="30" width="48" height="10" rx="5" fill="#16161D"/>'
            f'<circle cx="100" cy="112" r="40" fill="{acc}"/>'
            '<path d="M88 92 v18 M82 92 v12 q0 8 6 8 q6 0 6 -8 v-12 M88 112 v24" stroke="#16161D" stroke-width="5" fill="none" stroke-linecap="round"/><path d="M112 92 q-10 10 -4 24 h4 v20" stroke="#16161D" stroke-width="5" fill="none" stroke-linecap="round"/>'
            f'<text x="100" y="186" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="20" fill="#16161D">{esc(name)}</text>'
            f'<text x="100" y="212" text-anchor="middle" font-family="Pretendard" font-weight="600" font-size="15" fill="#7A7A85">{esc(sub)}</text>'
            '<circle cx="60" cy="300" r="26" fill="#FF4B3A"/><path d="M47 300 q13 -10 26 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>'
            '<circle cx="140" cy="300" r="26" fill="#2BC46B"/><path d="M128 296 q12 12 24 0" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/>'
            '</svg>')

def table_scene(x, y, s):
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s*0.62:.0f}" viewBox="0 0 400 250">'
            '<ellipse cx="200" cy="120" rx="196" ry="70" fill="#fff"/>'
            '<path d="M4 120 v30 c0 40 392 40 392 0 v-30" fill="#E9E2D6"/>'
            '<ellipse cx="200" cy="114" rx="70" ry="26" fill="#F3EEE6" stroke="#D8D0C2" stroke-width="4"/>'
            '<ellipse cx="200" cy="112" rx="40" ry="14" fill="#FF9A3D"/><circle cx="188" cy="108" r="6" fill="#2BC46B"/><circle cx="210" cy="110" r="5" fill="#FF4B3A"/>'
            '<rect x="100" y="80" width="8" height="64" rx="4" fill="#9AA0AA"/><path d="M96 80 v-20 M104 80 v-20 M112 80 v-20" stroke="#9AA0AA" stroke-width="4"/>'
            '<rect x="292" y="80" width="10" height="64" rx="5" fill="#9AA0AA"/><path d="M302 60 q14 10 0 34z" fill="#9AA0AA"/>'
            '<g transform="translate(280 30) rotate(6)"><path d="M0 50 L20 0 H96 L116 50Z" fill="#16161D"/>'
            '<text x="58" y="34" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="17" fill="#FFE04A">RESERVED</text></g>'
            '<path d="M60 150 v90 M340 150 v90" stroke="#C9BFAE" stroke-width="12" stroke-linecap="round"/>'
            '</svg>')

def clock(x, y, s, h=7, m=0, col='#fff'):
    import math
    ha = math.radians((h % 12 + m / 60) * 30 - 90); ma = math.radians(m * 6 - 90)
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 100 100">'
            f'<circle cx="50" cy="50" r="46" fill="{col}" stroke="#16161D" stroke-width="6"/>'
            + ''.join(f'<circle cx="{50+36*math.cos(math.radians(a)):.1f}" cy="{50+36*math.sin(math.radians(a)):.1f}" r="3" fill="#16161D"/>' for a in range(0, 360, 30)) +
            f'<path d="M50 50 L{50+22*math.cos(ha):.1f} {50+22*math.sin(ha):.1f}" stroke="#16161D" stroke-width="7" stroke-linecap="round"/>'
            f'<path d="M50 50 L{50+32*math.cos(ma):.1f} {50+32*math.sin(ma):.1f}" stroke="#FF4B3A" stroke-width="5" stroke-linecap="round"/>'
            '<circle cx="50" cy="50" r="5" fill="#16161D"/></svg>')

def icon(name, x, y, s, col, bg='#fff'):
    body = {
        'eye':   f'<path d="M8 50 Q50 8 92 50 Q50 92 8 50Z" fill="{bg}" stroke="#16161D" stroke-width="6"/><circle cx="50" cy="50" r="18" fill="{col}"/><circle cx="50" cy="50" r="8" fill="#16161D"/><circle cx="56" cy="44" r="4" fill="#fff"/>',
        'look':  f'<circle cx="42" cy="42" r="28" fill="{bg}" stroke="#16161D" stroke-width="7"/><circle cx="42" cy="42" r="14" fill="{col}"/><path d="M62 62 L88 88" stroke="#16161D" stroke-width="12" stroke-linecap="round"/>',
        'watch': f'<rect x="6" y="18" width="88" height="62" rx="10" fill="{bg}" stroke="#16161D" stroke-width="6"/><path d="M42 36 L64 49 L42 62Z" fill="{col}"/><path d="M34 92 H66" stroke="#16161D" stroke-width="6" stroke-linecap="round"/>',
        'speak': f'<path d="M10 20 H90 V66 H44 L24 86 V66 H10Z" fill="{bg}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/><circle cx="32" cy="43" r="6" fill="{col}"/><circle cx="50" cy="43" r="6" fill="{col}"/><circle cx="68" cy="43" r="6" fill="{col}"/>',
        'ear':   f'<path d="M30 40 C30 10 80 10 78 44 C76 64 58 64 58 82 C58 94 40 96 36 84" fill="{bg}" stroke="#16161D" stroke-width="7" stroke-linecap="round"/><path d="M46 42 C46 30 64 30 62 44" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round"/>',
        'pen':   f'<path d="M20 80 L70 30 L84 44 L34 94 L14 98Z" fill="{col}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>',
        'make':  f'<path d="M50 6 q8 10 0 18 q-8 -8 0 -18Z" fill="#FF9A3D" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/><rect x="46" y="24" width="8" height="20" rx="3" fill="{bg}" stroke="#16161D" stroke-width="5"/><rect x="12" y="44" width="76" height="46" rx="10" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M12 62 q10 12 19 0 q10 12 19 0 q10 12 19 0 q10 12 19 0" fill="none" stroke="{bg}" stroke-width="6" stroke-linecap="round"/>',
        'do':    f'<rect x="16" y="14" width="68" height="80" rx="10" fill="{bg}" stroke="#16161D" stroke-width="6"/><rect x="34" y="6" width="32" height="18" rx="7" fill="{col}" stroke="#16161D" stroke-width="5"/><path d="M30 44 l7 7 l12 -14 M30 70 l7 7 l12 -14" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M58 46 H72 M58 72 H72" stroke="#16161D" stroke-width="6" stroke-linecap="round"/>',
        'at':    f'<circle cx="50" cy="52" r="40" fill="{bg}" stroke="#16161D" stroke-width="6"/><path d="M50 52 V28 M50 52 L68 62" stroke="{col}" stroke-width="8" stroke-linecap="round"/><circle cx="50" cy="52" r="5" fill="#16161D"/><path d="M38 6 H62" stroke="#16161D" stroke-width="8" stroke-linecap="round"/>',
        'on':    f'<rect x="10" y="16" width="80" height="76" rx="12" fill="{bg}" stroke="#16161D" stroke-width="6"/><path d="M10 40 H90" stroke="#16161D" stroke-width="6"/><path d="M30 8 V24 M70 8 V24" stroke="#16161D" stroke-width="8" stroke-linecap="round"/><rect x="36" y="50" width="28" height="30" rx="6" fill="{col}" stroke="#16161D" stroke-width="5"/>',
        'in':    f'<rect x="10" y="16" width="80" height="76" rx="12" fill="{bg}" stroke="#16161D" stroke-width="6"/><rect x="10" y="16" width="80" height="24" rx="12" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M30 8 V24 M70 8 V24" stroke="#16161D" stroke-width="8" stroke-linecap="round"/>' + ''.join(f'<circle cx="{28+i*15}" cy="{56+j*16}" r="4.5" fill="#16161D"/>' for j in range(2) for i in range(4)),
        'borrow': f'<rect x="8" y="30" width="46" height="60" rx="7" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M20 30 V90" stroke="#16161D" stroke-width="5"/><path d="M94 26 H66 M78 12 L64 26 L78 40" fill="none" stroke="#16161D" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><circle cx="82" cy="70" r="14" fill="{bg}" stroke="#16161D" stroke-width="6"/>',
        'lend':  f'<rect x="46" y="30" width="46" height="60" rx="7" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M58 30 V90" stroke="#16161D" stroke-width="5"/><path d="M6 26 H34 M22 12 L36 26 L22 40" fill="none" stroke="#16161D" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><circle cx="20" cy="70" r="14" fill="{bg}" stroke="#16161D" stroke-width="6"/>',
        'n13':   f'<circle cx="50" cy="50" r="44" fill="{col}" stroke="#16161D" stroke-width="6"/><text x="50" y="68" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="52" fill="#16161D">13</text>',
        'n30':   f'<circle cx="50" cy="50" r="44" fill="{col}" stroke="#16161D" stroke-width="6"/><text x="50" y="68" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="52" fill="#16161D">30</text>',
        'fun':   f'<path d="M50 6 C26 6 14 24 14 40 C14 60 34 74 50 74 C66 74 86 60 86 40 C86 24 74 6 50 6Z" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M44 74 L56 74 L50 84Z" fill="#16161D"/><path d="M50 84 q-10 6 0 12" fill="none" stroke="#16161D" stroke-width="5" stroke-linecap="round"/><path d="M34 26 q6 -10 16 -10" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round"/>',
        'funny': f'<circle cx="50" cy="50" r="44" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M24 40 L38 46 L24 52 M76 40 L62 46 L76 52" fill="none" stroke="#16161D" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><path d="M28 60 Q50 92 72 60Z" fill="#16161D"/><path d="M38 72 Q50 82 62 72Z" fill="#FF8A8A"/>',
        'much':  f'<path d="M22 14 H78 L70 92 H30 Z" fill="{bg}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/><path d="M26 44 q12 -8 24 0 q12 8 24 0 L69 89 H31 Z" fill="{col}"/><path d="M22 14 H78 L70 92 H30 Z" fill="none" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>',
        'many':  ''.join(f'<circle cx="{cx}" cy="{cy}" r="17" fill="{col}" stroke="#16161D" stroke-width="5"/><path d="M{cx} {cy-17} q2 -9 9 -11" fill="none" stroke="#16161D" stroke-width="4" stroke-linecap="round"/>' for cx, cy in [(26,34),(64,30),(44,62),(80,64),(20,84)]),
        'come':  f'<circle cx="24" cy="26" r="15" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M6 92 C6 58 42 58 42 92Z" fill="{col}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/><path d="M96 50 H58 M74 32 L56 50 L74 68" fill="none" stroke="#16161D" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>',
        'go':    f'<path d="M58 96 V14 M58 16 H94 L84 32 L94 48 H58" fill="{col}" stroke="#16161D" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/><path d="M4 70 H36 M22 54 L38 70 L22 86" fill="none" stroke="#16161D" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>',
        'by':    f'<path d="M80 8 V94" stroke="#16161D" stroke-width="9" stroke-linecap="round"/><path d="M80 10 H52 L60 22 L52 34 H80" fill="#FF5B4F" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/><circle cx="36" cy="64" r="26" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M24 64 L33 74 L49 54" fill="none" stroke="#16161D" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>',
        'until': f'<path d="M86 14 V90" stroke="#16161D" stroke-width="9" stroke-linecap="round"/><rect x="8" y="36" width="72" height="32" rx="12" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M22 52 H60 M50 42 L62 52 L50 62" fill="none" stroke="#16161D" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>',
        'bulb':  f'<path d="M50 8 C24 8 14 32 22 50 C28 62 36 66 36 78 H64 C64 66 72 62 78 50 C86 32 76 8 50 8Z" fill="{col}" stroke="#16161D" stroke-width="6"/><path d="M38 88 H62" stroke="#16161D" stroke-width="7" stroke-linecap="round"/>',
    }[name]
    return f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 100 100">{body}</svg>'

def headphones(x, y, s, col):
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 200 200">'
            '<path d="M30 120 C20 30 180 30 170 120" fill="none" stroke="#16161D" stroke-width="18" stroke-linecap="round"/>'
            f'<rect x="14" y="104" width="50" height="80" rx="22" fill="{col}" stroke="#16161D" stroke-width="8"/>'
            f'<rect x="136" y="104" width="50" height="80" rx="22" fill="{col}" stroke="#16161D" stroke-width="8"/></svg>')

def wave(x, y, w, h, col, n=22, seed=3):
    import random
    r = random.Random(seed); bw = w / n
    bars = ''.join(f'<rect x="{i*bw+bw*0.2:.1f}" y="{h/2-hh/2:.1f}" width="{bw*0.6:.1f}" height="{hh:.1f}" rx="{bw*0.3:.1f}" fill="{col}"/>'
                   for i, hh in enumerate(h * (0.25 + 0.75 * abs(__import__("math").sin(i * 0.55 + r.random()))) for i in range(n)))
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}">{bars}</svg>'

def notebook(x, y, w, h, lines, acc):
    rows = ''
    for i, (t, hl) in enumerate(lines):
        yy = 92 + i * 64
        if hl: rows += f'<rect x="58" y="{yy-38}" width="{hl}" height="44" rx="6" fill="{acc}" opacity=".85"/>'
        rows += f'<text x="62" y="{yy}" font-family="Pretendard" font-weight="800" font-size="34" fill="#16161D">{esc(t)}</text>'
    rl = ''.join(f'<path d="M40 {104+i*64} H{w-30}" stroke="#D9E4F2" stroke-width="3"/>' for i in range(len(lines)))
    rings = ''.join(f'<circle cx="{60+i*((w-120)/5):.0f}" cy="16" r="11" fill="#16161D"/>' for i in range(6))
    return (f'<svg x="{x}" y="{y}" width="{w}" height="{h}" overflow="visible">'
            f'<rect x="12" y="14" width="{w-12}" height="{h-14}" rx="22" fill="#16161D"/>'
            f'<rect x="0" y="0" width="{w-12}" height="{h-14}" rx="22" fill="#fff" stroke="#16161D" stroke-width="6"/>'
            f'<path d="M40 30 V{h-30}" stroke="#FF9AA2" stroke-width="3"/>{rl}{rings}{rows}</svg>')

def map_card(x, y, s, acc):
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s*0.8:.0f}" viewBox="0 0 300 240">'
            '<path d="M10 30 L100 10 L200 30 L290 10 V210 L200 230 L100 210 L10 230Z" fill="#FFF7E6" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
            '<path d="M100 10 V210 M200 30 V230" stroke="#E8DCC4" stroke-width="4"/>'
            '<path d="M40 190 C80 150 120 170 150 130 S220 80 250 60" fill="none" stroke="#2D5BFF" stroke-width="9" stroke-dasharray="2 18" stroke-linecap="round"/>'
            f'<path d="M250 20 C226 20 214 38 214 54 C214 78 250 108 250 108 C250 108 286 78 286 54 C286 38 274 20 250 20Z" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
            '<circle cx="250" cy="54" r="11" fill="#fff" stroke="#16161D" stroke-width="5"/>'
            '<circle cx="40" cy="190" r="12" fill="#16161D"/></svg>')

def calendar(x, y, s, acc, top='SAT', num='29'):
    return (f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 200 200">'
            '<rect x="14" y="26" width="180" height="168" rx="22" fill="#16161D"/>'
            '<rect x="6" y="18" width="180" height="168" rx="22" fill="#fff" stroke="#16161D" stroke-width="6"/>'
            f'<path d="M6 70 V40 a22 22 0 0 1 22 -22 H164 a22 22 0 0 1 22 22 V70Z" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
            f'<text x="96" y="58" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="30" fill="#16161D">{top}</text>'
            f'<text x="96" y="160" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="82" fill="#16161D">{num}</text>'
            '<path d="M50 8 v26 M142 8 v26" stroke="#16161D" stroke-width="10" stroke-linecap="round"/></svg>')

def bubble(x, y, w, h, text, fill='#fff', tail='left', size=46, font='Pretendard', weight=900, col=INK, rot=0):
    tx = 0.22 * w if tail == 'left' else 0.78 * w
    tp = (f'<path d="M{tx-26} {h-8} L{tx-(40 if tail=="left" else -40)} {h+44} L{tx+26} {h-8}Z" fill="{fill}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
          f'<path d="M{tx-20} {h-12} L{tx+20} {h-12}" stroke="{fill}" stroke-width="10"/>') if tail else ''
    return (f'<div class="fit" style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg)">'
            f'<svg width="{w}" height="{h+50}" style="position:absolute;left:0;top:0;overflow:visible">'
            f'<rect x="8" y="10" width="{w-8}" height="{h-6}" rx="{min(h/2,40)}" fill="#16161D"/>'
            f'<rect x="0" y="0" width="{w-8}" height="{h-8}" rx="{min(h/2,40)}" fill="{fill}" stroke="#16161D" stroke-width="6"/>{tp}</svg>'
            f'<div class="t" style="position:absolute;left:24px;right:32px;top:0;height:{h-8}px;display:flex;align-items:center;justify-content:center;'
            f'font-family:{font};font-weight:{weight};font-size:{size}px;color:{col};white-space:nowrap">{esc(text)}</div></div>')

def sparkles(pts, col):
    return ''.join(f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 40 40"><path d="M20 0 L25 15 L40 20 L25 25 L20 40 L15 25 L0 20 L15 15Z" fill="{col}"/></svg>' for x, y, s in pts)

# ---------------------------------------------------------------- 장면 (위쪽 1200x700 영역)
def scene_svg(name, p, t):
    acc, deep = p['acc'], p['deep']
    if name == 'restaurant':
        return (person(230, 110, 320, skin=SKIN[1], hair='#2A1A10', style='bob', shirt='#2D5BFF', face='talk', hand='phone')
                + table_scene(60, 380, 640) + clock(600, 120, 150) + phone_call(820, 60, 230, 'Bella Table', 'calling…', acc)
                + sparkles([(120, 110, 50), (1060, 560, 40)], '#fff'))
    if name == 'directions':
        return (map_card(560, 110, 520, acc) + person(140, 150, 340, skin=SKIN[0], style='spiky', hair='#2A1A10', shirt=acc, face='wow', hand='wave')
                + sparkles([(480, 120, 50)], '#fff'))
    if name == 'shadowing':
        return (headphones(140, 110, 300, acc) + wave(480, 210, 600, 220, '#fff', 20, 5)
                + person(700, 330, 260, skin=SKIN[2], style='curly', hair='#3B2416', shirt=INK, face='talk')
                + icon('speak', 560, 120, 120, acc))
    if name == 'dictation':
        return (notebook(120, 110, 620, 400, [('I\'m ____ pick', 0), ('up a coffee.', 250), ('→ going to', 220)], acc)
                + headphones(800, 100, 260, acc) + person(830, 340, 250, skin=SKIN[0], style='long', hair='#5A2E12', shirt='#2D5BFF', face='think'))
    if name == 'review':
        return (notebook(110, 100, 600, 420, [('Today\'s note', 280), ('✓ I usually…', 0), ('✓ on my way', 0)], acc)
                + clock(780, 90, 200, 10, 10) + icon('pen', 760, 330, 160, acc)
                + person(900, 330, 230, skin=SKIN[1], style='bun', hair='#2A1A10', shirt='#fff', face='smile'))
    if name == 'opinion':
        return (bubble(560, 110, 460, 120, 'I think…', '#fff', 'left', 64, rot=-4)
                + bubble(640, 290, 470, 120, 'because…', acc, 'left', 64, rot=3)
                + person(130, 130, 380, skin=SKIN[3], style='short', hair='#16110C', shirt=acc, face='talk', glasses=True)
                + icon('bulb', 470, 60, 120, '#FFE04A'))
    if name == 'weekend':
        return (calendar(560, 90, 250, acc, 'SAT', '29') + calendar(820, 160, 230, '#fff', 'SUN', '30')
                + person(150, 140, 360, skin=SKIN[0], style='bob', hair='#3B2416', shirt=acc, face='smile', hand='wave')
                + sparkles([(560, 400, 60), (1060, 90, 44)], '#fff'))
    if name == 'wordblank':
        return (bubble(560, 110, 520, 160, '?!  It\'s a thing…', '#fff', 'left', 60, rot=-3)
                + person(150, 140, 360, skin=SKIN[2], style='short', hair='#2A1A10', shirt=acc, face='think', hand='chin')
                + icon('bulb', 900, 330, 170, '#FFE04A'))
    if name == 'selfintro':
        tag = ('<svg x="590" y="150" width="500" height="340" viewBox="0 0 500 340" overflow="visible"><g transform="rotate(4 250 170)">'
               '<rect x="14" y="16" width="480" height="320" rx="34" fill="#16161D"/>'
               '<rect x="0" y="0" width="480" height="320" rx="34" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               f'<path d="M0 124 V34 a34 34 0 0 1 34 -34 H446 a34 34 0 0 1 34 34 V124Z" fill="{deep}" stroke="#16161D" stroke-width="6"/>'
               '<text x="240" y="64" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="58" fill="#fff">HELLO</text>'
               '<text x="240" y="104" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="28" fill="#fff">my name is</text>'
               '<text x="240" y="246" text-anchor="middle" font-family="Jua, Pretendard" font-weight="900" font-size="104" fill="#16161D">Jisu</text>'
               '</g></svg>')
        return (tag + person(130, 150, 370, skin=SKIN[1], style='curly', hair='#3B2416', shirt=acc, face='smile', hand='wave', glasses=True)
                + sparkles([(520, 110, 54), (1090, 520, 44)], '#fff'))
    if name == 'diary':
        moon = ('<svg x="830" y="80" width="170" height="170" viewBox="0 0 100 100">'
                '<path d="M62 6 A46 46 0 1 0 94 62 A36 36 0 0 1 62 6Z" fill="#FFE04A" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/></svg>')
        return (notebook(110, 100, 640, 420, [('Dear diary,', 0), ('I had ramen today.', 300), ('It was so good!', 0)], '#FFE04A')
                + moon + icon('pen', 700, 360, 170, acc)
                + person(880, 320, 250, skin=SKIN[0], style='bun', hair='#5A2E12', shirt='#FF5B4F', face='wink')
                + sparkles([(1030, 110, 44), (790, 250, 36)], '#fff'))
    if name == 'selftalk':
        mug = ('<svg x="620" y="330" width="230" height="230" viewBox="0 0 100 100">'
               '<path d="M30 14 q6 8 0 14 M46 10 q6 8 0 14 M62 14 q6 8 0 14" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'
               '<path d="M74 44 h8 a12 12 0 0 1 0 24 h-8" fill="none" stroke="#16161D" stroke-width="6"/>'
               f'<path d="M16 36 H76 V78 a12 12 0 0 1 -12 12 H28 a12 12 0 0 1 -12 -12Z" fill="{deep}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/></svg>')
        return (person(110, 170, 400, skin=SKIN[2], style='bob', hair='#2A1A10', shirt='#2D5BFF', face='talk', hand='wave')
                + mug + clock(880, 330, 210, 8, 0)
                + sparkles([(1080, 90, 44), (520, 560, 40)], '#fff')
                + bubble(560, 130, 540, 124, 'Okay, what\'s next?', '#fff', 'left', 54, rot=-3))
    if name == 'summary':
        # 긴 글(왼쪽) → 세 줄 요약(오른쪽)
        lines = ''.join(f'<rect x="34" y="{150+i*34}" width="{w}" height="14" rx="7" fill="#C9CED8"/>' for i, w in enumerate([300, 280, 310, 250, 300, 270, 310, 180]))
        art = ('<svg x="80" y="170" width="400" height="470" viewBox="0 0 400 470" overflow="visible"><g transform="rotate(-4 200 235)">'
               '<rect x="14" y="16" width="380" height="440" rx="24" fill="#16161D"/>'
               '<rect x="0" y="0" width="380" height="440" rx="24" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               '<text x="34" y="70" font-family="Pretendard" font-weight="900" font-size="50" fill="#16161D">ARTICLE</text>'
               '<path d="M34 92 H346" stroke="#16161D" stroke-width="6"/>'
               f'<rect x="34" y="108" width="200" height="22" rx="8" fill="{deep}"/>'
               + lines + '</g></svg>')
        arrow = (f'<svg x="490" y="330" width="150" height="110" viewBox="0 0 150 110"><path d="M8 40 H86 V12 L142 55 L86 98 V70 H8Z" fill="{acc}" stroke="#16161D" stroke-width="7" stroke-linejoin="round"/></svg>')
        note = ('<svg x="650" y="150" width="380" height="290" viewBox="0 0 380 290" overflow="visible"><g transform="rotate(3 190 145)">'
                '<rect x="12" y="14" width="360" height="270" rx="24" fill="#16161D"/>'
                '<rect x="0" y="0" width="360" height="270" rx="24" fill="#fff" stroke="#16161D" stroke-width="6"/>'
                + ''.join(f'<circle cx="52" cy="{62+i*76}" r="26" fill="{acc}" stroke="#16161D" stroke-width="5"/>'
                          f'<text x="52" y="{75+i*76}" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="36" fill="#16161D">{i+1}</text>'
                          f'<text x="96" y="{75+i*76}" font-family="Pretendard" font-weight="800" font-size="36" fill="#16161D">{tx}</text>'
                          for i, tx in enumerate(["It&#39;s about…", "First… Also…", "I think…"]))
                + '</g></svg>')
        return (art + arrow + note
                + person(950, 410, 200, skin=SKIN[0], style='long', hair='#5A2E12', shirt='#FFE04A', face='smile', glasses=True)
                + sparkles([(560, 200, 50), (1090, 110, 44)], '#fff'))
    if name == 'hotel':
        # 호텔 프런트: 간판, 데스크와 벨, 카드키, 여행 가방
        sign = ('<svg x="440" y="64" width="330" height="120" viewBox="0 0 330 120" overflow="visible">'
                '<rect x="10" y="12" width="320" height="100" rx="22" fill="#16161D"/>'
                f'<rect x="0" y="0" width="320" height="100" rx="22" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                '<text x="160" y="70" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="60" fill="#16161D">CHECK-IN</text></svg>')
        desk = ('<svg x="60" y="470" width="760" height="250" viewBox="0 0 760 250" overflow="visible">'
                '<rect x="0" y="0" width="760" height="46" rx="16" fill="#fff" stroke="#16161D" stroke-width="6"/>'
                '<rect x="26" y="46" width="708" height="204" fill="#C98E5A" stroke="#16161D" stroke-width="6"/>'
                '<path d="M150 46 V250 M380 46 V250 M610 46 V250" stroke="#16161D" stroke-width="5" opacity=".35"/>'
                # 벨
                '<path d="M560 -6 a56 56 0 0 1 112 0Z" fill="#FFE04A" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                '<rect x="546" y="-8" width="140" height="14" rx="7" fill="#16161D"/>'
                '<rect x="608" y="-78" width="16" height="18" rx="6" fill="#16161D"/>'
                '<path d="M700 -70 l22 -16 M712 -40 l28 -4 M532 -70 l-22 -16" stroke="#fff" stroke-width="7" stroke-linecap="round"/>'
                '</svg>')
        key = ('<svg x="800" y="110" width="300" height="200" viewBox="0 0 300 200" overflow="visible"><g transform="rotate(8 150 100)">'
               '<rect x="12" y="14" width="280" height="176" rx="24" fill="#16161D"/>'
               '<rect x="0" y="0" width="280" height="176" rx="24" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               f'<rect x="0" y="0" width="280" height="56" rx="24" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
               '<text x="24" y="40" font-family="Pretendard" font-weight="900" font-size="30" fill="#16161D">ROOM KEY</text>'
               '<text x="24" y="140" font-family="Pretendard" font-weight="900" font-size="84" fill="#16161D">705</text>'
               '<rect x="206" y="84" width="50" height="62" rx="8" fill="#C9CED8" stroke="#16161D" stroke-width="5"/></g></svg>')
        bag = ('<svg x="880" y="400" width="230" height="320" viewBox="0 0 230 320" overflow="visible">'
               '<path d="M76 70 V16 H154 V70" fill="none" stroke="#16161D" stroke-width="12" stroke-linejoin="round"/>'
               '<rect x="20" y="70" width="190" height="220" rx="28" fill="#FF5B4F" stroke="#16161D" stroke-width="6"/>'
               '<path d="M70 70 V290 M160 70 V290" stroke="#16161D" stroke-width="6"/>'
               '<rect x="88" y="150" width="54" height="40" rx="8" fill="#fff" stroke="#16161D" stroke-width="5"/>'
               '<circle cx="62" cy="304" r="16" fill="#16161D"/><circle cx="168" cy="304" r="16" fill="#16161D"/></svg>')
        return (sign + person(250, 200, 300, skin=SKIN[3], style='short', hair='#16110C', shirt='#FF8DB8', face='smile', hand='wave')
                + desk + key + bag + sparkles([(330, 110, 50), (1110, 330, 40), (80, 250, 40)], '#fff'))
    if name == 'linking':
        # 단어 타일 세 개가 고리로 이어져 한 덩어리로 들리는 모습
        def tile(x, w, word, fill):
            return (f'<rect x="{x+10}" y="22" width="{w}" height="170" rx="30" fill="#16161D"/>'
                    f'<rect x="{x}" y="10" width="{w}" height="170" rx="30" fill="{fill}" stroke="#16161D" stroke-width="6"/>'
                    f'<text x="{x+w/2}" y="128" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="104" fill="#16161D">{word}</text>')
        def link(x):
            return (f'<path d="M{x-70} 196 Q{x} 300 {x+70} 196" fill="none" stroke="#16161D" stroke-width="20" stroke-linecap="round"/>'
                    f'<path d="M{x-70} 196 Q{x} 300 {x+70} 196" fill="none" stroke="#FF5B4F" stroke-width="10" stroke-linecap="round"/>')
        tiles = ('<svg x="90" y="200" width="800" height="330" viewBox="0 0 800 330" overflow="visible"><g transform="rotate(-3 400 150)">'
                 + link(300) + link(520)
                 + tile(0, 300, 'pick', '#fff') + tile(320, 180, 'it', '#FFE04A') + tile(520, 220, 'up', '#fff')
                 + '</g></svg>')
        return (tiles + headphones(900, 60, 230, acc)
                + person(880, 330, 260, skin=SKIN[1], style='spiky', hair='#5A2E12', shirt='#FF9A3D', face='wow')
                + sparkles([(100, 120, 50), (820, 120, 40)], '#fff'))
    if name == 'vocab':
        # 예문 단어 카드: 단어 카드(뒤)와 예문 카드(앞), 카드를 든 학생
        def card(x, y, w, h, rot, fill, inner):
            return (f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" overflow="visible"><g transform="rotate({rot} {w/2} {h/2})">'
                    f'<rect x="12" y="14" width="{w-12}" height="{h-14}" rx="30" fill="#16161D"/>'
                    f'<rect x="0" y="0" width="{w-12}" height="{h-14}" rx="30" fill="{fill}" stroke="#16161D" stroke-width="6"/>{inner}</g></svg>')
        back = card(560, 110, 400, 250, -7, '#FFE04A',
                    '<text x="194" y="92" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="30" fill="#16161D" opacity=".6">WORD</text>'
                    '<text x="194" y="176" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="84" fill="#16161D">borrow</text>')
        front = card(640, 330, 500, 270, 4, '#fff',
                     f'<rect x="36" y="34" width="150" height="44" rx="22" fill="{acc}"/>'
                     '<text x="111" y="66" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="26" fill="#fff">EXAMPLE</text>'
                     '<rect x="174" y="100" width="176" height="54" rx="8" fill="#FFE04A"/>'
                     '<text x="40" y="142" font-family="Pretendard" font-weight="900" font-size="50" fill="#16161D">Can I borrow</text>'
                     '<text x="40" y="206" font-family="Pretendard" font-weight="900" font-size="50" fill="#16161D">your pen?</text>')
        return (back + front + person(130, 190, 360, skin=SKIN[1], style='bun', hair='#3B2416', shirt='#fff', face='smile', hand='wave')
                + icon('pen', 1010, 130, 130, acc) + sparkles([(500, 130, 50), (540, 560, 40)], '#fff'))
    if name == 'filler':
        # 대답 전 시간 벌기: 생각하는 학생, 모래시계, "Well…" 말풍선
        glass = ('<svg x="800" y="200" width="270" height="380" viewBox="0 0 200 280" overflow="visible"><g transform="rotate(8 100 140)">'
                 '<rect x="22" y="14" width="170" height="26" rx="12" fill="#16161D"/><rect x="22" y="252" width="170" height="26" rx="12" fill="#16161D"/>'
                 '<path d="M32 30 H168 C168 96 118 112 118 140 C118 168 168 184 168 250 H32 C32 184 82 168 82 140 C82 112 32 96 32 30Z" fill="#fff" stroke="#16161D" stroke-width="7" stroke-linejoin="round"/>'
                 f'<path d="M52 70 H148 C138 100 112 112 100 126 C88 112 62 100 52 70Z" fill="{acc}"/>'
                 f'<path d="M100 126 V200" stroke="{acc}" stroke-width="6" stroke-dasharray="8 8"/>'
                 f'<path d="M44 244 C50 212 80 200 100 196 C120 200 150 212 156 244Z" fill="{acc}"/>'
                 '<rect x="10" y="4" width="180" height="26" rx="12" fill="#C98E5A" stroke="#16161D" stroke-width="6"/>'
                 '<rect x="10" y="242" width="180" height="26" rx="12" fill="#C98E5A" stroke="#16161D" stroke-width="6"/></g></svg>')
        dots = ''.join(f'<circle cx="{470+i*34}" cy="{250-i*34}" r="{9+i*4}" fill="#fff" stroke="#16161D" stroke-width="5"/>' for i in range(3))
        return (person(110, 170, 380, skin=SKIN[0], style='long', hair='#3B2416', shirt='#2D5BFF', face='think', glasses=True)
                + dots + glass + sparkles([(1090, 150, 46), (720, 520, 40)], '#fff')
                + bubble(560, 90, 300, 120, 'Well…', '#fff', 'left', 64, rot=-4))
    if name == 'chunking':
        # 끊어 읽기: 문장 카드에 빨간 빗금으로 쉬는 자리를 표시
        def ln(y, parts):
            sp = ''.join(f'<tspan fill="{"#FF3B2F" if s == "/" else "#16161D"}">{esc(s)} </tspan>' for s in parts)
            return f'<text x="44" y="{y}" font-family="Pretendard" font-weight="900" font-size="62" xml:space="preserve">{sp}</text>'
        card = ('<svg x="80" y="190" width="800" height="330" viewBox="0 0 800 330" overflow="visible"><g transform="rotate(-3 400 165)">'
                '<rect x="14" y="16" width="780" height="300" rx="30" fill="#16161D"/>'
                '<rect x="0" y="0" width="780" height="300" rx="30" fill="#fff" stroke="#16161D" stroke-width="6"/>'
                + ln(118, ['The man', '/', 'next to me']) + ln(170 + 62, ['/', 'was reading', '/', 'a book.'])
                + '</g></svg>')
        pause = ('<svg x="900" y="80" width="190" height="190" viewBox="0 0 100 100"><circle cx="54" cy="54" r="42" fill="#16161D"/>'
                 f'<circle cx="50" cy="50" r="42" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                 '<rect x="34" y="30" width="12" height="40" rx="4" fill="#fff"/><rect x="54" y="30" width="12" height="40" rx="4" fill="#fff"/></svg>')
        return (card + pause
                + person(870, 320, 270, skin=SKIN[2], style='bun', hair='#16110C', shirt='#FFE04A', face='talk')
                + sparkles([(90, 130, 50), (800, 110, 40)], '#fff'))
    if name == 'shopping':
        # 옷 가게: 옷걸이 행거에 걸린 옷, 가격표, 쇼핑백
        def tee(x, col):
            return (f'<g transform="translate({x} 0)"><path d="M60 0 q-16 0 -16 14 q0 8 16 12 L10 52 H110 L60 26" fill="none" stroke="#16161D" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
                    f'<path d="M22 56 L-12 84 L8 116 L26 102 V230 H94 V102 L112 116 L132 84 L98 56 Q60 84 22 56Z" fill="{col}" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/></g>')
        rack = ('<svg x="470" y="150" width="520" height="560" viewBox="0 0 520 560" overflow="visible">'
                '<path d="M20 14 H500" stroke="#16161D" stroke-width="14" stroke-linecap="round"/>'
                '<path d="M40 14 V540 M480 14 V540 M10 544 H70 M450 544 H510" stroke="#16161D" stroke-width="12" stroke-linecap="round"/>'
                + tee(70, '#fff') + tee(200, acc) + tee(330, '#FF8DB8') + '</svg>')
        tag = ('<svg x="930" y="330" width="210" height="170" viewBox="0 0 210 170" overflow="visible"><g transform="rotate(10 105 85)">'
               '<path d="M12 16 H152 L206 84 L152 152 H12Z" fill="#16161D"/>'
               '<path d="M0 6 H140 L194 74 L140 142 H0Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               '<circle cx="150" cy="74" r="10" fill="#16161D"/>'
               '<text x="66" y="92" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="52" fill="#FF3B2F">SALE</text></g></svg>')
        bag = ('<svg x="60" y="470" width="190" height="230" viewBox="0 0 190 230" overflow="visible">'
               '<path d="M56 70 V40 a38 38 0 0 1 76 0 V70" fill="none" stroke="#16161D" stroke-width="10"/>'
               '<rect x="10" y="64" width="170" height="160" rx="14" fill="#FF5B4F" stroke="#16161D" stroke-width="6"/>'
               '<path d="M62 150 l22 22 l44 -50" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        return (rack + tag + person(170, 210, 330, skin=SKIN[1], style='curly', hair='#2A1A10', shirt='#FFE04A', face='wink', hand='wave')
                + bag + sparkles([(420, 120, 50), (1080, 220, 44)], '#fff'))
    if name == 'reaction':
        # 맞장구: 놀란 표정의 학생과 반응 말풍선들, 하트·느낌표 배지
        heart = ('<svg x="930" y="330" width="170" height="170" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(10 50 50)">'
                 '<path d="M54 92 C10 60 6 34 22 20 C36 8 50 18 54 30 C58 18 72 8 86 20 C102 34 98 60 54 92Z" fill="#16161D"/>'
                 '<path d="M50 86 C6 54 2 28 18 14 C32 2 46 12 50 24 C54 12 68 2 82 14 C98 28 94 54 50 86Z" fill="#FF5B4F" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/></g></svg>')
        bang = ('<svg x="500" y="330" width="130" height="130" viewBox="0 0 100 100"><circle cx="54" cy="54" r="42" fill="#16161D"/>'
                '<circle cx="50" cy="50" r="42" fill="#FFE04A" stroke="#16161D" stroke-width="6"/>'
                '<rect x="43" y="22" width="14" height="36" rx="6" fill="#16161D"/><circle cx="50" cy="72" r="8" fill="#16161D"/></svg>')
        return (person(110, 180, 380, skin=SKIN[0], style='short', hair='#5A2E12', shirt='#1E8C5E', face='wow', hand='wave')
                + heart + bang + sparkles([(480, 150, 50), (1100, 250, 44), (860, 560, 36)], '#fff')
                + bubble(560, 150, 340, 124, 'Really?', '#fff', 'left', 66, rot=-4)
                + bubble(640, 440, 300, 110, 'Oh no!', '#fff', 'left', 56, rot=3))
    if name == 'subtitle':
        # 자막 듣기: 영상 화면과 자막 줄, CC 켜고 끄는 스위치, 헤드셋을 쓴 학생
        screen = ('<svg x="70" y="180" width="740" height="470" viewBox="0 0 740 470" overflow="visible"><g transform="rotate(-3 370 235)">'
                  '<rect x="14" y="16" width="720" height="430" rx="34" fill="#0A0A12"/>'
                  '<rect x="0" y="0" width="720" height="430" rx="34" fill="#16161D" stroke="#fff" stroke-width="6"/>'
                  '<rect x="24" y="24" width="672" height="382" rx="18" fill="#7FD3FF"/>'
                  '<circle cx="560" cy="110" r="46" fill="#FFE04A"/>'
                  '<path d="M24 300 Q180 200 330 290 T696 250 V388 a18 18 0 0 1 -18 18 H42 a18 18 0 0 1 -18 -18Z" fill="#2B9C6C"/>'
                  '<circle cx="360" cy="170" r="62" fill="#fff" opacity=".92"/><path d="M340 136 L398 170 L340 204Z" fill="#16161D"/>'
                  '<rect x="90" y="306" width="540" height="76" rx="12" fill="#16161D" opacity=".88"/>'
                  '<text x="360" y="360" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="50" fill="#fff">I&#39;m on my way.</text>'
                  '</g></svg>')
        toggle = ('<svg x="840" y="90" width="290" height="150" viewBox="0 0 290 150" overflow="visible"><g transform="rotate(5 145 75)">'
                  '<rect x="10" y="12" width="280" height="130" rx="65" fill="#0A0A12"/>'
                  f'<rect x="0" y="0" width="280" height="130" rx="65" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                  '<text x="92" y="88" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="64" fill="#16161D">CC</text>'
                  '<circle cx="212" cy="65" r="46" fill="#fff" stroke="#16161D" stroke-width="6"/></g></svg>')
        return (screen + toggle
                + person(850, 300, 290, skin=SKIN[2], style='long', hair='#16110C', shirt='#FF8DB8', face='smile', headset=True)
                + sparkles([(90, 130, 50), (770, 130, 40)], '#fff'))
    if name == 'cafe':
        # 카페 주문: 메뉴판, 계산대 뒤 직원, 테이크아웃 컵, 주문하는 손님
        menu = ('<svg x="570" y="112" width="220" height="220" viewBox="0 0 250 250" overflow="visible">'
                '<rect x="6" y="6" width="238" height="238" rx="18" fill="#16161D" stroke="#fff" stroke-width="6"/>'
                f'<text x="125" y="62" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="40" fill="{acc}">MENU</text>'
                + ''.join(f'<text x="30" y="{112+i*44}" font-family="Pretendard" font-weight="700" font-size="27" fill="#fff">{n}</text>'
                          f'<text x="220" y="{112+i*44}" text-anchor="end" font-family="Pretendard" font-weight="700" font-size="27" fill="#fff">{c}</text>'
                          for i, (n, c) in enumerate([('Latte', '4.5'), ('Americano', '4.0'), ('Mocha', '5.0')]))
                + '</svg>')
        counter = ('<rect x="520" y="520" width="700" height="200" rx="18" fill="#C98E66" stroke="#16161D" stroke-width="6"/>'
                   '<rect x="500" y="496" width="740" height="44" rx="14" fill="#F3E3CF" stroke="#16161D" stroke-width="6"/>')
        cup = ('<svg x="610" y="352" width="135" height="180" viewBox="0 0 150 200" overflow="visible">'
               '<path d="M60 0 L72 50" stroke="#FF5B4F" stroke-width="10" stroke-linecap="round"/>'
               '<rect x="14" y="44" width="122" height="22" rx="10" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               '<path d="M24 66 H126 L114 192 H36Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               f'<path d="M29 104 H121 L117 150 H33Z" fill="{acc}" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/></svg>')
        return (menu + person(840, 190, 300, skin=SKIN[0], style='short', hair='#5A2E12', shirt='#1E8C5E', face='smile')
                + counter + cup
                + person(90, 200, 360, skin=SKIN[1], style='bun', hair='#2A1A10', shirt='#FF8DB8', face='talk', hand='wave')
                + sparkles([(500, 150, 46), (1100, 130, 38), (470, 420, 34)], '#fff'))
    if name == 'taxi':
        # 택시 타기: 지붕등 켠 택시, 목적지 핀, 손 흔들어 택시를 잡는 학생
        car = ('<svg x="430" y="230" width="720" height="420" viewBox="0 0 720 420" overflow="visible">'
               '<ellipse cx="360" cy="392" rx="340" ry="18" fill="#000" opacity=".28"/>'
               '<rect x="296" y="20" width="150" height="62" rx="14" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               '<text x="371" y="66" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="44" fill="#16161D">TAXI</text>'
               '<path d="M150 190 L226 92 Q236 80 254 80 H500 Q518 80 530 94 L600 190Z" fill="#FFD60A" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               '<path d="M198 186 L252 112 H356 V186Z" fill="#BFE6FF" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               '<path d="M384 186 V112 H492 L546 186Z" fill="#BFE6FF" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               '<path d="M30 318 V236 Q30 196 74 190 H640 Q694 196 696 250 V318 Q696 336 678 336 H48 Q30 336 30 318Z" fill="#FFD60A" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               + ''.join(f'<rect x="{150+i*44}" y="240" width="22" height="22" fill="#16161D"/><rect x="{172+i*44}" y="262" width="22" height="22" fill="#16161D"/>' for i in range(9)) +
               '<path d="M370 196 V330" stroke="#16161D" stroke-width="5"/><rect x="392" y="210" width="44" height="12" rx="6" fill="#16161D"/><rect x="224" y="210" width="44" height="12" rx="6" fill="#16161D"/>'
               '<rect x="24" y="226" width="34" height="40" rx="12" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               '<rect x="666" y="232" width="32" height="36" rx="10" fill="#FF4B3A" stroke="#16161D" stroke-width="6"/>'
               '<circle cx="176" cy="336" r="62" fill="#16161D"/><circle cx="176" cy="336" r="26" fill="#D7DAE0"/>'
               '<circle cx="540" cy="336" r="62" fill="#16161D"/><circle cx="540" cy="336" r="26" fill="#D7DAE0"/></svg>')
        pin = ('<svg x="960" y="100" width="150" height="190" viewBox="0 0 100 126" overflow="visible">'
               f'<path d="M50 6 C22 6 6 28 6 48 C6 78 50 120 50 120 C50 120 94 78 94 48 C94 28 78 6 50 6Z" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
               '<circle cx="50" cy="48" r="16" fill="#fff" stroke="#16161D" stroke-width="5"/></svg>')
        road = '<path d="M0 668 H1200" stroke="#fff" stroke-width="8" stroke-dasharray="60 44" opacity=".35"/>'
        return (road + pin + car
                + person(90, 200, 350, skin=SKIN[1], style='bob', hair='#3B2416', shirt='#FF9A3D', face='talk', hand='wave', glasses=True)
                + sparkles([(470, 150, 50), (860, 170, 38)], '#fff'))
    if name == 'recording':
        # 발음 녹음: 녹음 중인 휴대폰 화면(빨간 REC, 시간, 파형, 마이크)과 말하는 학생, 재생 배지
        import math
        bars = ''.join(f'<rect x="{52+i*20}" y="{250-h/2:.0f}" width="11" height="{h:.0f}" rx="5.5" fill="{"#FF4B3A" if i<9 else "#C9CCD6"}"/>'
                       for i, h in enumerate(30 + 110 * abs(math.sin(i * 0.9 + 0.6)) for i in range(15)))
        phone = ('<svg x="560" y="120" width="400" height="560" viewBox="0 0 400 560" overflow="visible"><g transform="rotate(6 200 280)">'
                 '<rect x="16" y="18" width="380" height="530" rx="50" fill="#0A0A12"/>'
                 '<rect x="0" y="0" width="380" height="530" rx="50" fill="#16161D"/>'
                 '<rect x="20" y="22" width="340" height="486" rx="34" fill="#F7F4EE"/>'
                 '<rect x="150" y="34" width="80" height="14" rx="7" fill="#16161D"/>'
                 '<circle cx="124" cy="104" r="14" fill="#FF4B3A"/>'
                 '<text x="150" y="120" font-family="Pretendard" font-weight="900" font-size="44" fill="#16161D">REC</text>'
                 '<text x="190" y="184" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="40" fill="#7A7A85">00:15</text>'
                 + bars +
                 '<circle cx="190" cy="410" r="68" fill="#FF4B3A" stroke="#16161D" stroke-width="6"/>'
                 '<rect x="170" y="366" width="40" height="62" rx="20" fill="#fff"/>'
                 '<path d="M156 404 q0 36 34 36 q34 0 34 -36 M190 440 v18" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round"/>'
                 '</g></svg>')
        play = ('<svg x="970" y="150" width="170" height="170" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(-8 50 50)">'
                '<circle cx="55" cy="55" r="44" fill="#16161D"/><circle cx="50" cy="50" r="44" fill="#FFE04A" stroke="#16161D" stroke-width="6"/>'
                '<path d="M40 30 L72 50 L40 70Z" fill="#16161D"/></g></svg>')
        waves = ('<path d="M452 330 q30 40 0 80 M492 300 q52 70 0 140" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round"/>')
        return (phone + play + waves
                + person(100, 220, 340, skin=SKIN[3], style='bun', hair='#16110C', shirt='#FF5B4F', face='talk')
                + icon('ear', 990, 400, 130, acc) + sparkles([(480, 150, 46), (1090, 560, 36)], '#fff'))
    if name == 'correction':
        # 교정 받기: 틀린 단어에 빨간 줄을 긋고 고친 단어를 적은 종이, 빨간 펜, 확인 배지, 웃는 학생
        paper = ('<svg x="500" y="130" width="620" height="470" viewBox="0 0 620 470" overflow="visible"><g transform="rotate(4 310 235)">'
                 '<rect x="14" y="16" width="600" height="440" rx="30" fill="#0A0A12" opacity=".9"/>'
                 '<rect x="0" y="0" width="600" height="440" rx="30" fill="#FFFDF6" stroke="#16161D" stroke-width="6"/>'
                 '<path d="M50 150 H550 M50 330 H550" stroke="#D9DCE6" stroke-width="4"/>'
                 '<text x="54" y="122" font-family="Pretendard" font-weight="900" font-size="68" fill="#16161D">Yesterday I</text>'
                 '<text x="40" y="226" font-family="Jua" font-size="72" fill="#FF3B30">went</text>'
                 '<text x="54" y="306" font-family="Pretendard" font-weight="900" font-size="68" fill="#9A9AA6">go</text>'
                 '<path d="M44 290 L150 276" stroke="#FF3B30" stroke-width="10" stroke-linecap="round"/>'
                 '<text x="176" y="306" font-family="Pretendard" font-weight="900" font-size="68" fill="#16161D">to Jeju.</text>'
                 f'<rect x="54" y="356" width="330" height="56" rx="28" fill="{acc}" stroke="#16161D" stroke-width="5"/>'
                 '<text x="219" y="396" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="34" fill="#16161D">go → went</text>'
                 '</g></svg>')
        check = ('<svg x="1000" y="90" width="150" height="150" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(8 50 50)">'
                 '<circle cx="55" cy="55" r="44" fill="#16161D"/><circle cx="50" cy="50" r="44" fill="#3FDDA8" stroke="#16161D" stroke-width="6"/>'
                 '<path d="M30 52 L45 66 L72 36" fill="none" stroke="#16161D" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></g></svg>')
        return (paper + check + icon('pen', 960, 400, 170, '#FF3B30')
                + person(90, 220, 350, skin=SKIN[2], style='curly', hair='#2A1A10', shirt='#FFE04A', face='smile', headset=True)
                + sparkles([(440, 130, 50), (470, 560, 36)], '#fff'))
    if name == 'lostfound':
        # 분실물 센터: LOST & FOUND 간판과 창구, 선반 위 물건(우산·가방), 물음표가 붙은 지갑, 걱정하는 학생
        sign = ('<svg x="520" y="70" width="600" height="130" viewBox="0 0 600 130" overflow="visible"><g transform="rotate(-3 300 65)">'
                '<rect x="10" y="12" width="580" height="110" rx="24" fill="#0A0A12"/>'
                f'<rect x="0" y="0" width="580" height="110" rx="24" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                '<text x="290" y="76" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="62" fill="#16161D">LOST &amp; FOUND</text></g></svg>')
        desk = ('<svg x="480" y="240" width="680" height="460" viewBox="0 0 680 460" overflow="visible">'
                '<rect x="20" y="150" width="640" height="24" rx="8" fill="#16161D"/>'
                '<path d="M130 150 V96 M130 96 q-64 -84 -100 0 Z" fill="#FF5B4F" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                '<path d="M130 60 V150 q0 18 -16 18" fill="none" stroke="#16161D" stroke-width="7" stroke-linecap="round"/>'
                '<path d="M130 96 q64 -84 100 0 Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                '<path d="M300 70 q0 -44 50 -44 q50 0 50 44" fill="none" stroke="#16161D" stroke-width="10"/>'
                '<rect x="262" y="64" width="176" height="88" rx="18" fill="#5EC3FF" stroke="#16161D" stroke-width="6"/>'
                '<rect x="330" y="92" width="40" height="26" rx="6" fill="#fff" stroke="#16161D" stroke-width="5"/>'
                '<rect x="490" y="86" width="130" height="66" rx="12" fill="#FFE04A" stroke="#16161D" stroke-width="6"/>'
                '<path d="M490 108 H620" stroke="#16161D" stroke-width="5"/>'
                '<rect x="0" y="250" width="680" height="210" rx="26" fill="#FFFDF6" stroke="#16161D" stroke-width="6"/>'
                '<rect x="0" y="250" width="680" height="46" rx="20" fill="#16161D"/>'
                '<g transform="translate(-170 -6) rotate(-8 340 372)">'
                '<rect x="238" y="322" width="220" height="130" rx="20" fill="#0A0A12" opacity="0"/>'
                '<rect x="228" y="312" width="220" height="130" rx="20" fill="#8B5A3C" stroke="#16161D" stroke-width="6"/>'
                '<path d="M228 356 H448" stroke="#16161D" stroke-width="5"/>'
                '<rect x="392" y="342" width="72" height="44" rx="14" fill="#C98E66" stroke="#16161D" stroke-width="5"/><circle cx="414" cy="364" r="8" fill="#FFE04A" stroke="#16161D" stroke-width="4"/></g>'
                '</svg>')
        q = ('<svg x="1010" y="430" width="150" height="150" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(10 50 50)">'
             '<circle cx="55" cy="55" r="44" fill="#16161D"/><circle cx="50" cy="50" r="44" fill="#FF5B4F" stroke="#16161D" stroke-width="6"/>'
             '<text x="50" y="72" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="64" fill="#fff">?</text></g></svg>')
        return (sign + desk + q
                + person(80, 230, 350, skin=SKIN[0], style='spiky', hair='#2A1A10', shirt='#FFE04A', face='wow')
                + sparkles([(430, 200, 46), (60, 150, 36)], '#fff'))
    if name == 'refund':
        # 환불 창구: RETURNS 간판, 계산대 위 쇼핑백과 긴 영수증, 되돌아가는 화살표, 말하는 학생
        sign = ('<svg x="540" y="70" width="560" height="130" viewBox="0 0 560 130" overflow="visible"><g transform="rotate(3 280 65)">'
                '<rect x="10" y="12" width="540" height="110" rx="24" fill="#0A0A12"/>'
                f'<rect x="0" y="0" width="540" height="110" rx="24" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                '<text x="270" y="76" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="62" fill="#16161D">RETURNS</text></g></svg>')
        desk = ('<svg x="480" y="230" width="680" height="470" viewBox="0 0 680 470" overflow="visible">'
                # 쇼핑백
                '<path d="M96 96 q0 -62 54 -62 q54 0 54 62" fill="none" stroke="#16161D" stroke-width="9"/>'
                '<path d="M50 92 H250 L266 262 H34 Z" fill="#5EC3FF" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                '<path d="M112 150 l38 -22 l38 22 l-16 14 v50 h-44 v-50 Z" fill="#fff" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/>'
                # 영수증
                '<g transform="rotate(7 470 150)">'
                '<path d="M380 30 H560 V250 l-22 -16 l-23 16 l-22 -16 l-23 16 l-23 -16 l-22 16 l-23 -16 l-22 16 Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                '<text x="470" y="78" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="30" fill="#16161D">RECEIPT</text>'
                '<path d="M404 108 H536 M404 138 H500 M404 168 H536" stroke="#B9C2D0" stroke-width="8" stroke-linecap="round"/>'
                '<path d="M404 204 H460" stroke="#16161D" stroke-width="8" stroke-linecap="round"/>'
                '<path d="M492 204 H536" stroke="#FF5B4F" stroke-width="8" stroke-linecap="round"/></g>'
                # 계산대
                '<rect x="0" y="262" width="680" height="208" rx="26" fill="#FFFDF6" stroke="#16161D" stroke-width="6"/>'
                '<rect x="0" y="262" width="680" height="46" rx="20" fill="#16161D"/>'
                '</svg>')
        arrow = ('<svg x="990" y="440" width="160" height="160" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(-8 50 50)">'
                 '<circle cx="55" cy="55" r="44" fill="#16161D"/><circle cx="50" cy="50" r="44" fill="#FFE04A" stroke="#16161D" stroke-width="6"/>'
                 '<path d="M70 58 q0 14 -18 14 H36 M46 60 L32 72 L46 84" transform="translate(0 -14)" fill="none" stroke="#16161D" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
                 '<path d="M30 42 q0 -14 18 -14 H64 M54 16 L68 28 L54 40" fill="none" stroke="#16161D" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></g></svg>')
        return (sign + desk + arrow
                + person(80, 230, 350, skin=SKIN[2], style='bun', hair='#3B2416', shirt='#2D5BFF', face='talk')
                + sparkles([(440, 190, 46), (60, 150, 36)], '#fff'))
    if name == 'spaced':
        # 복습 주기: 오늘·내일·일주일 뒤 달력 세 장이 화살표로 이어지고, 각 장에 체크 표시. 윙크하는 학생
        def chk(x, y):
            return (f'<svg x="{x}" y="{y}" width="84" height="84" viewBox="0 0 100 100" overflow="visible">'
                    '<circle cx="55" cy="55" r="44" fill="#16161D"/><circle cx="50" cy="50" r="44" fill="#3FDDA8" stroke="#16161D" stroke-width="6"/>'
                    '<path d="M30 52 L45 66 L72 36" fill="none" stroke="#16161D" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        def arrow(x, y):
            return (f'<path d="M{x} {y} q34 -40 68 0" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/>'
                    f'<path d="M{x+50} {y-22} L{x+70} {y+2} L{x+40} {y+6}" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
        cals = (calendar(430, 300, 220, '#FFE04A', top='오늘', num='1')
                + calendar(690, 220, 220, '#5EC3FF', top='내일', num='2')
                + calendar(950, 140, 220, '#FF8A5C', top='7일 뒤', num='3'))
        return (arrow(610, 270) + arrow(870, 190) + cals
                + chk(580, 470) + chk(840, 390) + chk(1100, 310)
                + person(60, 240, 340, skin=SKIN[2], style='long', hair='#3B2416', shirt='#2D5BFF', face='wink', glasses=True)
                + sparkles([(420, 150, 50), (1010, 590, 40)], '#fff'))
    if name == 'example':
        # 예문 부탁하기: 예문 카드 세 장이 겹쳐 있고 맨 위 카드에 e.g. 배지와 밑줄 친 표현. 손 든 학생
        def card(x, y, rot, fill, body):
            return (f'<svg x="{x}" y="{y}" width="560" height="300" viewBox="0 0 560 300" overflow="visible"><g transform="rotate({rot} 280 150)">'
                    '<rect x="12" y="14" width="540" height="280" rx="30" fill="#0A0A12" opacity=".9"/>'
                    f'<rect x="0" y="0" width="540" height="280" rx="30" fill="{fill}" stroke="#16161D" stroke-width="6"/>{body}</g></svg>')
        top = ('<rect x="36" y="32" width="130" height="60" rx="30" fill="#FF5B4F" stroke="#16161D" stroke-width="5"/>'
               '<text x="101" y="75" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="38" fill="#fff">e.g.</text>'
               '<rect x="146" y="128" width="118" height="62" rx="10" fill="#FFE04A"/>'
               '<text x="40" y="176" font-family="Pretendard" font-weight="900" font-size="58" fill="#16161D">I’m into hiking.</text>'
               '<path d="M40 226 H400" stroke="#D9DCE6" stroke-width="8" stroke-linecap="round"/>')
        return (card(560, 110, 9, '#5EC3FF', '') + card(540, 190, -2, '#FF8DB8', '') + card(500, 290, -7, '#FFFDF6', top)
                + icon('bulb', 1010, 70, 150, '#FFE04A')
                + person(70, 230, 350, skin=SKIN[1], style='bob', hair='#5A2E12', shirt='#2D5BFF', face='talk', headset=True, hand='wave')
                + sparkles([(440, 140, 48), (1090, 560, 40)], '#fff'))
    if name == 'greeting':
        # 안부 인사: "How are you?" 말풍선 아래 줄 그어진 "I'm fine." 쪽지와 기분 얼굴 세 개(신남·피곤·바쁨). 손 흔드는 학생
        def mood(x, y, fill, eyes, mouth, rot=0):
            return (f'<svg x="{x}" y="{y}" width="150" height="150" viewBox="0 0 100 100" overflow="visible"><g transform="rotate({rot} 50 50)">'
                    '<circle cx="55" cy="55" r="44" fill="#16161D"/>'
                    f'<circle cx="50" cy="50" r="44" fill="{fill}" stroke="#16161D" stroke-width="6"/>{eyes}{mouth}</g></svg>')
        happy = mood(520, 440, '#FFE04A',
                     '<path d="M28 42 Q36 32 44 42 M56 42 Q64 32 72 42" fill="none" stroke="#16161D" stroke-width="6" stroke-linecap="round"/>',
                     '<path d="M30 58 Q50 84 70 58Z" fill="#16161D"/>', -6)
        tired = mood(700, 470, '#B7A3FF',
                     '<path d="M26 44 H44 M56 44 H74" stroke="#16161D" stroke-width="6" stroke-linecap="round"/>',
                     '<ellipse cx="50" cy="68" rx="9" ry="11" fill="#16161D"/>'
                     '<text x="78" y="20" font-family="Pretendard" font-weight="900" font-size="26" fill="#16161D">z</text>', 4)
        busy = mood(880, 440, '#FF8A5C',
                    '<circle cx="36" cy="44" r="6" fill="#16161D"/><circle cx="64" cy="44" r="6" fill="#16161D"/>'
                    '<path d="M80 22 q8 12 0 18 q-8 -6 0 -18Z" fill="#5EC3FF" stroke="#16161D" stroke-width="3"/>',
                    '<path d="M34 68 q8 -8 16 0 q8 8 16 0" fill="none" stroke="#16161D" stroke-width="6" stroke-linecap="round"/>', 7)
        fine = ('<svg x="820" y="300" width="300" height="100" viewBox="0 0 300 100" overflow="visible"><g transform="rotate(5 150 50)">'
                '<rect x="6" y="8" width="290" height="84" rx="20" fill="#16161D"/>'
                '<rect x="0" y="0" width="290" height="84" rx="20" fill="#fff" stroke="#16161D" stroke-width="5"/>'
                '<text x="145" y="58" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="46" fill="#9A9AA6">I’m fine.</text>'
                '<path d="M30 46 L262 38" stroke="#FF3B30" stroke-width="9" stroke-linecap="round"/></g></svg>')
        return (person(80, 210, 370, skin=SKIN[3], style='curly', hair='#16110C', shirt='#FF5B4F', face='smile', headset=True, hand='wave')
                + fine + happy + tired + busy
                + sparkles([(450, 170, 48), (1100, 180, 40)], '#fff')
                + bubble(500, 150, 480, 124, 'How are you?', '#fff', 'left', 62, rot=-3))
    if name == 'stress':
        # 단어 강세: ba-NA-na 음절 블록 세 개 중 가운데만 크게, 위에 강세 점. 박자 맞춰 말하는 학생
        def blk(x, y, s, txt, fill, fs):
            return (f'<rect x="{x+12}" y="{y+14}" width="{s}" height="{s}" rx="{s*0.18:.0f}" fill="#0A0A12"/>'
                    f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{s*0.18:.0f}" fill="{fill}" stroke="#16161D" stroke-width="6"/>'
                    f'<text x="{x+s/2}" y="{y+s/2+fs*0.34:.0f}" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="{fs}" fill="#16161D">{txt}</text>')
        dot = ('<circle cx="776" cy="150" r="30" fill="#0A0A12"/><circle cx="770" cy="144" r="30" fill="#FF5B4F" stroke="#16161D" stroke-width="6"/>')
        small = '<circle cx="545" cy="290" r="13" fill="#fff" opacity=".85"/><circle cx="995" cy="290" r="13" fill="#fff" opacity=".85"/>'
        beat = ('<path d="M1090 250 q26 30 0 60 M1124 226 q46 54 0 108" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/>')
        return (blk(470, 330, 150, 'ba', '#fff', 74) + blk(640, 200, 260, 'NA', acc, 150) + blk(920, 330, 150, 'na', '#fff', 74)
                + dot + small + beat
                + person(70, 230, 350, skin=SKIN[0], style='bun', hair='#5A2E12', shirt='#4FDDB0', face='talk', hand='chin')
                + sparkles([(440, 130, 48), (1090, 520, 40)], '#fff'))
    if name == 'rentcar':
        # 렌터카 창구: RENT A CAR 간판, 옆에서 본 빨간 자동차, 열쇠 배지, 손 흔드는 학생
        sign = ('<svg x="520" y="70" width="600" height="130" viewBox="0 0 600 130" overflow="visible"><g transform="rotate(-3 300 65)">'
                '<rect x="10" y="12" width="580" height="110" rx="24" fill="#0A0A12"/>'
                f'<rect x="0" y="0" width="580" height="110" rx="24" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                '<text x="290" y="76" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="62" fill="#16161D">RENT A CAR</text></g></svg>')
        car = ('<svg x="450" y="262" width="620" height="330" viewBox="0 0 620 330" overflow="visible">'
               '<ellipse cx="310" cy="304" rx="290" ry="16" fill="#0A0A12" opacity=".35"/>'
               '<path d="M30 220 Q30 170 80 160 L170 150 L230 70 Q240 56 262 56 H420 Q444 56 458 74 L510 150 L560 162 Q596 170 596 210 V236 Q596 256 576 256 H50 Q30 256 30 236 Z" fill="#FF5B4F" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
               '<path d="M200 150 L246 84 H322 V150 Z" fill="#CFE9FF" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/>'
               '<path d="M342 84 H414 L462 150 H342 Z" fill="#CFE9FF" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/>'
               '<path d="M332 150 V250" stroke="#16161D" stroke-width="5"/><path d="M352 178 H386" stroke="#16161D" stroke-width="8" stroke-linecap="round"/>'
               '<rect x="566" y="186" width="28" height="24" rx="8" fill="#FFE04A" stroke="#16161D" stroke-width="5"/>'
               '<rect x="30" y="190" width="18" height="24" rx="6" fill="#fff" stroke="#16161D" stroke-width="5"/>'
               '<path d="M36 232 H590" stroke="#B8231A" stroke-width="8" stroke-linecap="round"/>'
               + ''.join(f'<circle cx="{cx}" cy="256" r="48" fill="#16161D"/><circle cx="{cx}" cy="256" r="21" fill="#D9DCE6"/><circle cx="{cx}" cy="256" r="7" fill="#16161D"/>' for cx in (150, 470))
               + '</svg>')
        key = ('<svg x="1020" y="212" width="150" height="150" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(10 50 50)">'
               '<circle cx="55" cy="55" r="44" fill="#16161D"/><circle cx="50" cy="50" r="44" fill="#fff" stroke="#16161D" stroke-width="6"/>'
               '<circle cx="34" cy="50" r="13" fill="#FFE04A" stroke="#16161D" stroke-width="8"/>'
               '<path d="M47 50 H80 M68 50 V63 M80 50 V61" fill="none" stroke="#16161D" stroke-width="8" stroke-linecap="round"/></g></svg>')
        return (sign + car + key
                + person(70, 230, 350, skin=SKIN[1], style='curly', hair='#2A1A10', shirt='#FF9A3D', face='smile', hand='wave')
                + sparkles([(440, 190, 46), (60, 150, 36)], '#fff'))
    if name == 'thmirror':
        # th 발음: 탁상 거울에 비친 입 모양(윗니 아래로 살짝 나온 혀끝), th 블록과 think·this 꼬리표, 놀란 표정의 학생
        mirror = ('<svg x="450" y="96" width="440" height="520" viewBox="0 0 440 520" overflow="visible">'
                  '<rect x="204" y="400" width="40" height="76" fill="#16161D"/>'
                  '<rect x="128" y="470" width="200" height="38" rx="19" fill="#0A0A12"/>'
                  f'<rect x="120" y="462" width="200" height="38" rx="19" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                  '<circle cx="232" cy="222" r="206" fill="#0A0A12"/>'
                  f'<circle cx="220" cy="210" r="206" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                  '<circle cx="220" cy="210" r="172" fill="#FFE3D0" stroke="#16161D" stroke-width="6"/>'
                  '<path d="M88 212 Q150 146 220 170 Q290 146 352 212 Q292 306 220 306 Q148 306 88 212 Z" fill="#E2574C" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                  '<path d="M122 212 Q220 188 318 212 Q280 274 220 274 Q160 274 122 212 Z" fill="#5A1A1A"/>'
                  '<ellipse cx="220" cy="246" rx="60" ry="27" fill="#FF8FA3" stroke="#16161D" stroke-width="5"/>'
                  '<path d="M140 208 Q220 192 300 208 L296 234 Q220 222 144 234 Z" fill="#fff" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/>'
                  '<path d="M180 202 V227 M220 199 V224 M260 202 V227" stroke="#C9CED8" stroke-width="3"/>'
                  '<path d="M96 120 Q130 74 186 58" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity=".9"/></svg>')
        def blk(x, y, s, txt, fill, fs):
            return (f'<rect x="{x+12}" y="{y+14}" width="{s}" height="{s}" rx="{s*0.18:.0f}" fill="#0A0A12"/>'
                    f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{s*0.18:.0f}" fill="{fill}" stroke="#16161D" stroke-width="6"/>'
                    f'<text x="{x+s/2}" y="{y+s/2+fs*0.3:.0f}" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="{fs}" fill="#16161D">{txt}</text>')
        def tag(x, y, w, txt, fill, rot):
            return (f'<g transform="rotate({rot} {x+w/2} {y+40})"><rect x="{x+7}" y="{y+9}" width="{w}" height="80" rx="40" fill="#0A0A12"/>'
                    f'<rect x="{x}" y="{y}" width="{w}" height="80" rx="40" fill="{fill}" stroke="#16161D" stroke-width="6"/>'
                    f'<text x="{x+w/2}" y="{y+56}" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="48" fill="#16161D">{txt}</text></g>')
        return (mirror + blk(940, 90, 200, 'th', '#fff', 124)
                + tag(930, 350, 220, 'think', '#5EC3FF', -5) + tag(960, 460, 180, 'this', '#FF8DB8', 4)
                + person(50, 240, 340, skin=SKIN[0], style='bob', hair='#16110C', shirt='#FF5B4F', face='wow', glasses=True)
                + sparkles([(410, 130, 48), (900, 300, 36)], '#fff'))
    if name == 'experience':
        # 경험 말하기: "Have you ever…?" 말풍선, 여행 사진 두 장(산·바다)과 체크 도장, 놀란 학생
        def photo(x, y, rot, inner, cap):
            return (f'<svg x="{x}" y="{y}" width="300" height="340" viewBox="0 0 300 340" overflow="visible"><g transform="rotate({rot} 150 170)">'
                    '<rect x="12" y="14" width="290" height="330" rx="14" fill="#0A0A12"/>'
                    '<rect x="0" y="0" width="290" height="330" rx="14" fill="#fff" stroke="#16161D" stroke-width="6"/>'
                    f'<g transform="translate(22 22)">{inner}<rect x="0" y="0" width="246" height="210" fill="none" stroke="#16161D" stroke-width="5"/></g>'
                    f'<text x="145" y="292" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="38" fill="#16161D">{cap}</text></g></svg>')
        mountain = ('<rect x="0" y="0" width="246" height="210" fill="#BFE6FF"/><circle cx="196" cy="50" r="26" fill="#FFE04A" stroke="#16161D" stroke-width="5"/>'
                    '<path d="M0 210 L84 70 L150 210Z" fill="#1E8C5E" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/>'
                    '<path d="M100 210 L176 104 L246 210Z" fill="#2B9C6C" stroke="#16161D" stroke-width="5" stroke-linejoin="round"/>'
                    '<path d="M66 100 L84 70 L102 104 L90 96 L82 108 L74 96Z" fill="#fff" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/>')
        sea = ('<rect x="0" y="0" width="246" height="210" fill="#FFD9D2"/><circle cx="123" cy="112" r="46" fill="#FF5B4F" stroke="#16161D" stroke-width="5"/>'
               '<rect x="0" y="118" width="246" height="92" fill="#2D5BFF"/><path d="M0 118 H246" stroke="#16161D" stroke-width="5"/>'
               '<path d="M20 150 q14 -12 28 0 q14 12 28 0 M130 176 q14 -12 28 0 q14 12 28 0 M160 142 q12 -10 24 0" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round"/>')
        stamp = ('<svg x="1020" y="190" width="150" height="150" viewBox="0 0 100 100" overflow="visible"><g transform="rotate(10 50 50)">'
                 '<circle cx="55" cy="55" r="44" fill="#0A0A12"/>'
                 f'<circle cx="50" cy="50" r="44" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                 '<path d="M28 52 L44 68 L74 34" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/></g></svg>')
        return (photo(520, 250, -7, mountain, 'Jeju, 2024') + photo(850, 210, 6, sea, 'Busan') + stamp
                + bubble(470, 70, 600, 120, 'Have you ever…?', '#fff', 'left', 58, rot=-2)
                + person(70, 250, 350, skin=SKIN[2], style='curly', hair='#2A1A10', shirt='#fff', face='wow')
                + sparkles([(1110, 90, 40), (440, 560, 38), (800, 570, 36)], '#fff'))
    if name == 'cinema':
        # 영화관 매표소: TICKETS 간판, 큰 영화표와 팝콘 통, 좌석 번호 꼬리표, 웃는 학생
        sign = ('<svg x="520" y="64" width="520" height="124" viewBox="0 0 520 124" overflow="visible"><g transform="rotate(-3 260 62)">'
                '<rect x="10" y="12" width="500" height="104" rx="24" fill="#0A0A12"/>'
                '<rect x="0" y="0" width="500" height="104" rx="24" fill="#FFE04A" stroke="#16161D" stroke-width="6"/>'
                + ''.join(f'<circle cx="{30+i*40}" cy="14" r="6" fill="#FF5B4F"/><circle cx="{30+i*40}" cy="90" r="6" fill="#FF5B4F"/>' for i in range(12)) +
                '<text x="250" y="72" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="58" fill="#16161D">TICKETS</text></g></svg>')
        ticket = ('<svg x="440" y="250" width="440" height="230" viewBox="0 0 440 230" overflow="visible"><g transform="rotate(-6 220 115)">'
                  '<path d="M12 14 H432 V84 a30 30 0 0 0 0 60 V222 H12 V144 a30 30 0 0 0 0 -60 Z" fill="#0A0A12"/>'
                  '<path d="M0 0 H420 V70 a30 30 0 0 0 0 60 V208 H0 V130 a30 30 0 0 0 0 -60 Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                  '<path d="M300 14 V194" stroke="#16161D" stroke-width="5" stroke-dasharray="4 14" stroke-linecap="round"/>'
                  '<text x="50" y="72" font-family="Pretendard" font-weight="900" font-size="46" fill="#16161D">MOVIE</text>'
                  '<text x="50" y="124" font-family="Pretendard" font-weight="800" font-size="34" fill="#8A8A96">7:30 PM</text>'
                  '<path d="M50 158 H240" stroke="#B9C2D0" stroke-width="10" stroke-linecap="round"/>'
                  '<text x="352" y="96" text-anchor="middle" font-family="Pretendard" font-weight="800" font-size="26" fill="#8A8A96">SEAT</text>'
                  '<text x="352" y="150" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="54" fill="#FF5B4F">F7</text></g></svg>')
        popcorn = ('<svg x="880" y="230" width="270" height="440" viewBox="0 0 270 440" overflow="visible">'
                   + ''.join(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#FFF3C4" stroke="#16161D" stroke-width="6"/>' for cx, cy, r in
                             [(60,120,40),(120,84,46),(188,100,42),(224,140,34),(92,150,36),(156,146,40),(140,40,26),(40,60,22)]) +
                   '<path d="M34 164 H250 L222 440 H56 Z" fill="#0A0A12" transform="translate(10 10)"/>'
                   '<path d="M24 164 H240 L212 430 H46 Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                   '<path d="M67 164 L80 430 H113 L110 164 Z M153 164 L150 430 H183 L196 164 Z" fill="#FF5B4F"/>'
                   '<path d="M24 164 H240 L212 430 H46 Z" fill="none" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/></svg>')
        return (sign + ticket + popcorn
                + person(70, 240, 350, skin=SKIN[0], style='spiky', hair='#5A2E12', shirt='#2D5BFF', face='wink')
                + sparkles([(430, 180, 46), (1090, 120, 40), (700, 560, 36)], '#fff'))
    if name == 'copying':
        # 영어 필사: 펼친 책(왼쪽 원문에 형광펜)과 오른쪽 손글씨 줄, 큰 연필, 집중한 학생
        book = ('<svg x="400" y="110" width="700" height="520" viewBox="0 0 700 520" overflow="visible">'
                '<path d="M18 46 Q190 4 362 50 Q534 4 706 46 V500 Q534 458 362 504 Q190 458 18 500 Z" fill="#0A0A12"/>'
                '<path d="M0 30 Q175 -12 350 34 Q525 -12 700 30 V484 Q525 442 350 488 Q175 442 0 484 Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                '<path d="M350 34 V488" stroke="#16161D" stroke-width="6"/>'
                f'<rect x="44" y="92" width="250" height="52" rx="8" fill="{acc}" opacity=".9" transform="rotate(-3 170 118)"/>'
                '<text x="52" y="132" font-family="Pretendard" font-weight="900" font-size="38" fill="#16161D" transform="rotate(-3 170 118)">Take your time.</text>'
                '<path d="M52 200 H300 M52 250 H260 M52 300 H300 M52 350 H220 M52 400 H290" stroke="#C9CED8" stroke-width="10" stroke-linecap="round" transform="rotate(-3 170 300)"/>'
                '<path d="M400 150 H652 M400 232 H652 M400 314 H652 M400 396 H652" stroke="#D9E4F2" stroke-width="4" transform="rotate(3 526 270)"/>'
                '<text x="402" y="136" font-family="Jua, Pretendard" font-weight="800" font-size="36" fill="#2D5BFF" transform="rotate(3 526 270)">Take your time.</text>'
                '<text x="402" y="218" font-family="Jua, Pretendard" font-weight="800" font-size="36" fill="#2D5BFF" transform="rotate(3 526 270)">Take your</text>'
                '</svg>')
        pencil = ('<svg x="900" y="300" width="250" height="250" viewBox="0 0 100 100" overflow="visible">'
                  '<path d="M24 84 L74 34 L88 48 L38 98 L18 102Z" fill="#0A0A12" transform="translate(4 4)"/>'
                  '<path d="M20 80 L70 30 L84 44 L34 94 L14 98Z" fill="#FFE04A" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/>'
                  '<path d="M70 30 L80 20 Q88 16 92 24 Q96 30 90 36 L84 44 Z" fill="#FF8DB8" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/>'
                  '<path d="M20 80 L34 94 L14 98 Z" fill="#FFDCC2" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/><path d="M17 92 L22 96 L14 98Z" fill="#16161D"/></svg>')
        return (book + pencil
                + person(50, 250, 340, skin=SKIN[3], style='long', hair='#16110C', shirt='#FFD27A', face='think')
                + sparkles([(380, 110, 46), (1110, 150, 40)], '#fff'))
    if name == 'plans':
        # 계획 말하기: "Any plans?" 말풍선, MY PLANS 플래너(요일 꼬리표와 할 일 세 줄), 종이비행기, 웃는 학생
        def row(y, tag, tagcol, text, w):
            return (f'<rect x="40" y="{y}" width="120" height="62" rx="16" fill="{tagcol}" stroke="#16161D" stroke-width="5"/>'
                    f'<text x="100" y="{y+44}" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="34" fill="#16161D">{tag}</text>'
                    f'<text x="184" y="{y+45}" font-family="Jua, Pretendard" font-weight="800" font-size="42" fill="#16161D">{text}</text>'
                    f'<path d="M184 {y+62} H{184+w}" stroke="#D9E4F2" stroke-width="4"/>')
        planner = ('<svg x="500" y="200" width="560" height="430" viewBox="0 0 560 430" overflow="visible"><g transform="rotate(3 280 215)">'
                   '<rect x="14" y="16" width="540" height="410" rx="26" fill="#0A0A12"/>'
                   '<rect x="0" y="0" width="540" height="410" rx="26" fill="#fff" stroke="#16161D" stroke-width="6"/>'
                   f'<path d="M0 96 V26 a26 26 0 0 1 26 -26 H514 a26 26 0 0 1 26 26 V96Z" fill="{acc}" stroke="#16161D" stroke-width="6"/>'
                   f'<text x="40" y="66" font-family="Pretendard" font-weight="900" font-size="46" fill="{"#fff" if acc in ("#1F2B7A","#2A2A80","#2D2DA8") else "#16161D"}">MY PLANS</text>'
                   + ''.join(f'<circle cx="{410+i*42}" cy="48" r="12" fill="#fff" stroke="#16161D" stroke-width="5"/>' for i in range(3))
                   + row(126, 'SAT', '#FFE04A', 'go hiking', 300) + row(216, 'SUN', '#FF8DB8', 'meet a friend', 300)
                   + row(306, 'MON', '#BFE6FF', 'start yoga?', 300) + '</g></svg>')
        plane = ('<svg x="990" y="90" width="170" height="150" viewBox="0 0 170 150" overflow="visible">'
                 '<path d="M10 150 q30 -40 70 -50" fill="none" stroke="#fff" stroke-width="7" stroke-dasharray="4 16" stroke-linecap="round"/>'
                 '<path d="M170 0 L60 46 L98 66 L104 110 L124 74 Z" fill="#0A0A12" transform="translate(6 8)"/>'
                 '<path d="M170 0 L60 46 L98 66 L104 110 L124 74 Z" fill="#fff" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/>'
                 '<path d="M170 0 L98 66" stroke="#16161D" stroke-width="5"/></svg>')
        return (planner + plane
                + bubble(430, 64, 520, 116, 'Any plans?', '#fff', 'left', 60, rot=-3)
                + person(60, 250, 350, skin=SKIN[1], style='bun', hair='#5A2E12', shirt='#FF5B4F', face='smile', glasses=True)
                + sparkles([(1100, 420, 40), (440, 560, 38)], '#fff'))
    if name == 'wrongnote':
        # 오답 노트: 틀린 문장에 빨간 줄, 아래에 고친 문장과 형광펜, 빨간 펜, 깨달은 표정의 학생
        note = ('<svg x="430" y="96" width="640" height="530" viewBox="0 0 640 530" overflow="visible"><g transform="rotate(-3 320 265)">'
                '<rect x="14" y="16" width="620" height="510" rx="24" fill="#0A0A12"/>'
                '<rect x="0" y="0" width="620" height="510" rx="24" fill="#fff" stroke="#16161D" stroke-width="6"/>'
                + ''.join(f'<circle cx="{60+i*100}" cy="18" r="12" fill="#16161D"/>' for i in range(6)) +
                '<path d="M44 40 V480" stroke="#FF9AA2" stroke-width="4"/>'
                '<path d="M70 190 H580 M70 320 H580 M70 440 H580" stroke="#D9E4F2" stroke-width="4"/>'
                '<circle cx="104" cy="136" r="30" fill="#FF5B4F" stroke="#16161D" stroke-width="5"/>'
                '<path d="M90 122 L118 150 M118 122 L90 150" stroke="#fff" stroke-width="9" stroke-linecap="round"/>'
                '<text x="152" y="156" font-family="Jua, Pretendard" font-weight="800" font-size="52" fill="#8A8A96">I goed there.</text>'
                '<path d="M196 142 q60 -14 118 0" fill="none" stroke="#FF5B4F" stroke-width="8" stroke-linecap="round"/>'
                f'<rect x="196" y="236" width="150" height="62" rx="8" fill="{acc}" opacity=".9"/>'
                '<circle cx="104" cy="266" r="30" fill="#2BC46B" stroke="#16161D" stroke-width="5"/>'
                '<path d="M88 266 L100 280 L122 252" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
                '<text x="152" y="286" font-family="Jua, Pretendard" font-weight="800" font-size="52" fill="#16161D">I went there.</text>'
                '<text x="80" y="404" font-family="Pretendard" font-weight="800" font-size="36" fill="#2D5BFF">go → went (과거형)</text>'
                '</g></svg>')
        pen = ('<svg x="930" y="330" width="230" height="230" viewBox="0 0 100 100" overflow="visible">'
               '<path d="M24 84 L74 34 L88 48 L38 98 L18 102Z" fill="#0A0A12" transform="translate(4 4)"/>'
               '<path d="M20 80 L70 30 L84 44 L34 94 L14 98Z" fill="#FF5B4F" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/>'
               '<path d="M70 30 L80 20 Q88 16 92 24 Q96 30 90 36 L84 44 Z" fill="#fff" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/>'
               '<path d="M20 80 L34 94 L14 98 Z" fill="#fff" stroke="#16161D" stroke-width="4" stroke-linejoin="round"/><path d="M17 92 L22 96 L14 98Z" fill="#FF5B4F"/></svg>')
        return (note + pen
                + person(50, 260, 340, skin=SKIN[0], style='short', hair='#16110C', shirt='#4FDDB0', face='wow')
                + icon('bulb', 330, 150, 110, '#FFE04A')
                + sparkles([(1110, 110, 44), (400, 90, 40)], '#fff'))
    if name == 'routine':
        # 하루 일과 말하기: 아침·낮·밤 시계 세 개가 점선으로 이어지고 아래에 할 일 꼬리표, 해와 달, 말하는 학생
        def stop(x, y, h, m, tag, tagcol, text):
            return (clock(x, y, 170, h, m)
                    + f'<rect x="{x-14}" y="{y+190}" width="198" height="64" rx="18" fill="#0A0A12" transform="translate(6 7)"/>'
                    f'<rect x="{x-14}" y="{y+190}" width="198" height="64" rx="18" fill="{tagcol}" stroke="#16161D" stroke-width="5"/>'
                    f'<text x="{x+85}" y="{y+235}" text-anchor="middle" font-family="Pretendard" font-weight="900" font-size="36" fill="#16161D">{tag}</text>'
                    f'<text x="{x+85}" y="{y+304}" text-anchor="middle" font-family="Jua, Pretendard" font-weight="800" font-size="40" fill="#fff">{text}</text>')
        path = '<path d="M560 270 q60 -50 110 20 M790 330 q60 -60 110 -20" fill="none" stroke="#fff" stroke-width="8" stroke-dasharray="4 18" stroke-linecap="round"/>'
        sun = ('<svg x="440" y="60" width="120" height="120" viewBox="0 0 100 100">'
               + ''.join(f'<path d="M50 4 V16" stroke="#16161D" stroke-width="6" stroke-linecap="round" transform="rotate({a} 50 50)"/>' for a in range(0, 360, 45))
               + '<circle cx="50" cy="50" r="24" fill="#FFE04A" stroke="#16161D" stroke-width="6"/></svg>')
        moon = ('<svg x="1050" y="70" width="110" height="110" viewBox="0 0 100 100">'
                '<path d="M66 10 A42 42 0 1 0 90 66 A34 34 0 0 1 66 10Z" fill="#FFF3B0" stroke="#16161D" stroke-width="6" stroke-linejoin="round"/></svg>')
        return (path + stop(420, 200, 7, 0, '7 AM', '#FFE04A', 'get up')
                + stop(660, 250, 12, 30, '12:30', '#fff', 'have lunch')
                + stop(900, 200, 10, 0, '10 PM', '#C6B6FF', 'read')
                + sun + moon
                + person(40, 250, 350, skin=SKIN[2], style='curly', hair='#2A1A10', shirt='#FFE04A', face='talk', hand='wave')
                + sparkles([(360, 130, 44), (1120, 560, 36)], '#fff'))
    raise SystemExit('알 수 없는 scene: ' + name)

# ---------------------------------------------------------------- 레이아웃
def page(inner, p):
    dot = p['dot']
    return f'''<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{FONTS}/black-han-sans/font.css"><link rel="stylesheet" href="{FONTS}/jua/font.css">
<style>
@font-face{{font-family:Pretendard;font-weight:900;src:url({FONTS}/Pretendard-Black.woff2)}}
@font-face{{font-family:Pretendard;font-weight:800;src:url({FONTS}/Pretendard-ExtraBold.woff2)}}
@font-face{{font-family:Pretendard;font-weight:700;src:url({FONTS}/Pretendard-Bold.woff2)}}
@font-face{{font-family:Pretendard;font-weight:600;src:url({FONTS}/Pretendard-SemiBold.woff2)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:1200px;overflow:hidden;background:{p['bg']};
 background-image:radial-gradient({dot} 5px,transparent 6px);background-size:44px 44px;font-family:Pretendard}}
.abs{{position:absolute}}
.title{{font-family:'Black Han Sans';line-height:1.08;color:{INK};white-space:nowrap}}
</style></head><body>{inner}
<script>
document.fonts.ready.then(()=>{{
 document.querySelectorAll('[data-fit]').forEach(el=>{{let s=parseFloat(getComputedStyle(el).fontSize);
  const max=+el.dataset.fit; while(el.scrollWidth>max && s>20){{s-=2;el.style.fontSize=s+'px'}} }});
 document.querySelectorAll('.fit .t').forEach(el=>{{let s=parseFloat(getComputedStyle(el).fontSize);
  while(el.scrollWidth>el.clientWidth && s>18){{s-=2;el.style.fontSize=s+'px'}} }});
 document.body.dataset.ready=1;}});
</script></body></html>'''

def chrome(cat, p):
    label, bg, fg = CAT[cat]
    brand_col = '#fff' if p['dark'] else INK
    return (f'<div class="abs" style="left:64px;top:56px;padding:12px 26px;border-radius:40px;background:{bg};border:5px solid {INK};'
            f'font-weight:900;font-size:34px;color:{fg};box-shadow:6px 6px 0 {INK}">{label}</div>'
            '')

def title_panel(t, p, top=740):
    hook = t.get('hook')
    kick = t.get('kicker', '')
    l1, l2 = t['title']
    out = (f'<div class="abs" style="left:48px;right:48px;top:{top}px;bottom:48px;background:#fff;border:6px solid {INK};border-radius:40px;box-shadow:12px 12px 0 {INK}"></div>'
           f'<div class="abs" style="left:96px;top:{top+44}px;font-weight:900;font-size:40px;color:{p["deep"] if not p["dark"] else p["bg"]}">{esc(kick)}</div>'
           f'<div class="abs" style="right:96px;top:{top+50}px;font-weight:800;font-size:30px;color:#8A8A96">아인잉글리쉬</div>'
           f'<div class="abs title" data-fit="1000" style="left:94px;top:{top+100}px;font-size:118px">{esc(l1)}</div>'
           f'<div class="abs title" data-fit="1000" style="left:94px;top:{top+228}px;font-size:118px">'
           f'<span style="background:linear-gradient(transparent 58%, {p["acc"] if p["acc"] not in ("#1F2B7A","#2A2A80","#2D2DA8") else "#FFE04A"} 58%)">{esc(l2)}</span></div>')
    if hook:
        out += bubble(620, top - 110, 520, 104, hook, p['acc'] if p['acc'] not in ('#1F2B7A', '#2A2A80', '#2D2DA8') else '#FFE04A',
                      tail='right', size=40, weight=800, rot=-3)
    return out

BUBBLE_RE = re.compile(r'<div class="fit".*?</div></div>', re.S)

def layout_scene(t, p, cat):
    # bubble()은 HTML div라 SVG 안에 두면 뒤에 오는 그림을 밀어낸다(좌표 무시).
    # 장면에서 말풍선만 빼서 SVG 위에 따로 얹는다. 좌표계는 페이지와 같다.
    sc = scene_svg(t["scene"], p, t)
    bubbles = ''.join(BUBBLE_RE.findall(sc)); sc = BUBBLE_RE.sub('', sc)
    return page(f'<svg class="abs" style="left:0;top:0" width="1200" height="760" overflow="visible">{sc}</svg>'
                + bubbles + chrome(cat, p) + title_panel(t, p), p)

def layout_versus(t, p, cat):
    words = t['words']; n = len(words); gap = 28; w = (1200 - 2 * 64 - gap * (n - 1)) / n
    tiles = ''
    tile_cols = ['#FFFFFF', p['acc'] if p['acc'] not in ('#1F2B7A', '#2A2A80', '#2D2DA8') else '#FFE04A', '#FFFFFF', '#FFE04A']
    for i, wd in enumerate(words):
        x = 64 + i * (w + gap); rot = (-3, 2, -2, 3)[i % 4]; fill = tile_cols[i % len(tile_cols)]
        tiles += (f'<div class="abs" style="left:{x:.0f}px;top:200px;width:{w:.0f}px;height:440px;transform:rotate({rot}deg);'
                  f'background:{fill};border:6px solid {INK};border-radius:36px;box-shadow:12px 12px 0 {INK};text-align:center">'
                  f'<svg width="150" height="150" style="display:block;margin:36px auto 0">{icon(wd.get("icon","eye"),0,0,150,p["bg"] if fill!="#FFFFFF" else (p["acc"] if p["acc"] not in ("#1F2B7A","#2A2A80","#2D2DA8") else "#FF5B4F"))}</svg>'
                  f'<div data-fit="{w-40:.0f}" style="display:inline-block;font-family:Pretendard;font-weight:900;font-size:{100 if n<=3 else 80}px;line-height:1;margin-top:20px;color:{INK};white-space:nowrap">{esc(wd["w"])}</div>'
                  f'<div style="font-weight:800;font-size:40px;margin-top:22px;color:#4A4A55">{esc(wd["ko"])}</div></div>')
    peek = person(980, 560, 190, skin=SKIN[1], style='short', hair='#2A1A10', shirt=INK, face=t.get('face', 'wow'))
    return page(chrome(cat, p) + tiles + title_panel(t, p, 760)
                + f'<svg class="abs" style="left:0;top:0;pointer-events:none" width="1200" height="1200" overflow="visible">{peek}</svg>', p)

def layout_call(t, p, cat):
    pp = t.get('people', {})
    win = (f'<div class="abs" style="left:64px;top:150px;width:1072px;height:520px;background:#16161D;border-radius:36px;box-shadow:12px 12px 0 rgba(0,0,0,.25)"></div>'
           f'<div class="abs" style="left:92px;top:178px;width:500px;height:420px;background:#CFE0FF;border-radius:24px;overflow:hidden">'
           f'<svg width="500" height="420">{person(80, 60, 340, skin=SKIN[0], style="spiky", hair="#2A1A10", shirt="#2D5BFF", face=pp.get("student","think"), headset=True)}</svg></div>'
           f'<div class="abs" style="left:608px;top:178px;width:500px;height:420px;background:#FFD9D2;border-radius:24px;overflow:hidden">'
           f'<svg width="500" height="420">{person(80, 60, 340, skin=SKIN[1], style="long", hair="#5A2E12", shirt="#FF5B4F", face="smile", headset=True)}</svg></div>'
           '<div class="abs" style="left:92px;top:612px;display:flex;gap:18px">'
           + ''.join(f'<div style="width:44px;height:44px;border-radius:22px;background:{c}"></div>' for c in ('#3A3A46', '#3A3A46', '#FF4B3A')) + '</div>'
           '<div class="abs" style="left:110px;top:200px;padding:6px 16px;border-radius:12px;background:rgba(0,0,0,.55);color:#fff;font-weight:800;font-size:26px">Me</div>'
           '<div class="abs" style="left:626px;top:200px;padding:6px 16px;border-radius:12px;background:rgba(0,0,0,.55);color:#fff;font-weight:800;font-size:26px">Teacher</div>')
    b = pp.get('bubble')
    bub = bubble(380, 84, 620, 110, b, '#fff', 'left', 44, weight=800, rot=-2) if b else ''
    t2 = dict(t); t2.pop('hook', None)
    return page(chrome(cat, p) + win + bub + title_panel(t2, p), p)

LAYOUT = {'scene': layout_scene, 'versus': layout_versus, 'call': layout_call}

def render(posts, outdir):
    from playwright.sync_api import sync_playwright
    os.makedirs(outdir, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 1200, 'height': 1200}, device_scale_factor=1)
        for post in posts:
            t = post['thumbnail']; p = PALETTES[t['palette']]
            htm = LAYOUT[t.get('layout', 'scene')](t, p, post['category'])
            hp = os.path.join(outdir, f"{post['prefix']}_thumbnail.html")
            open(hp, 'w').write(htm)
            pg.goto('file://' + os.path.abspath(hp)); pg.wait_for_selector('body[data-ready]', timeout=15000)
            pg.wait_for_timeout(200)
            fn = os.path.join(outdir, f"{post['prefix']}_thumbnail_1200.png"); pg.screenshot(path=fn); os.remove(hp)
            print(fn, (1200, 1200))
        br.close()

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])); render([p for p in spec['posts'] if 'title' in p['thumbnail']], sys.argv[2])
