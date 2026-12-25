import os
import struct
import zlib

S = 2
W = H = 1024
SW = SH = W * S
PAL = {
    "ink": (54, 31, 25), "wall": (240, 210, 166), "wall2": (205, 151, 103),
    "cream": (255, 239, 201), "white": (255, 250, 229), "snow": (198, 226, 239),
    "night": (45, 78, 103), "blue": (94, 143, 164), "floor": (37, 65, 53),
    "green": (41, 91, 58), "leaf": (77, 126, 65), "red": (171, 48, 39),
    "gold": (244, 174, 67), "glow": (255, 194, 91), "wood": (137, 76, 43),
    "wood2": (181, 111, 57), "ginger": (190, 103, 48), "dark": (38, 34, 31),
}
FONT = {
"A":("01110","10001","10001","11111","10001","10001","10001"),
"B":("11110","10001","10001","11110","10001","10001","11110"),
"C":("01111","10000","10000","10000","10000","10000","01111"),
"D":("11110","10001","10001","10001","10001","10001","11110"),
"E":("11111","10000","10000","11110","10000","10000","11111"),
"F":("11111","10000","10000","11110","10000","10000","10000"),
"G":("01111","10000","10000","10111","10001","10001","01111"),
"H":("10001","10001","10001","11111","10001","10001","10001"),
"I":("11111","00100","00100","00100","00100","00100","11111"),
"J":("00111","00010","00010","00010","10010","10010","01100"),
"K":("10001","10010","10100","11000","10100","10010","10001"),
"L":("10000","10000","10000","10000","10000","10000","11111"),
"M":("10001","11011","10101","10101","10001","10001","10001"),
"N":("10001","11001","10101","10011","10001","10001","10001"),
"O":("01110","10001","10001","10001","10001","10001","01110"),
"P":("11110","10001","10001","11110","10000","10000","10000"),
"Q":("01110","10001","10001","10001","10101","10010","01101"),
"R":("11110","10001","10001","11110","10100","10010","10001"),
"S":("01111","10000","10000","01110","00001","00001","11110"),
"T":("11111","00100","00100","00100","00100","00100","00100"),
"U":("10001","10001","10001","10001","10001","10001","01110"),
"V":("10001","10001","10001","10001","10001","01010","00100"),
"W":("10001","10001","10001","10101","10101","10101","01010"),
"X":("10001","10001","01010","00100","01010","10001","10001"),
"Y":("10001","10001","01010","00100","00100","00100","00100"),
"Z":("11111","00001","00010","00100","01000","10000","11111"),
"0":("01110","10001","10011","10101","11001","10001","01110"),
"1":("00100","01100","00100","00100","00100","00100","01110"),
"2":("01110","10001","00001","00010","00100","01000","11111"),
"3":("11110","00001","00001","01110","00001","00001","11110"),
"4":("00010","00110","01010","10010","11111","00010","00010"),
"5":("11111","10000","10000","11110","00001","00001","11110"),
"6":("01110","10000","10000","11110","10001","10001","01110"),
"7":("11111","00001","00010","00100","01000","01000","01000"),
"8":("01110","10001","10001","01110","10001","10001","01110"),
"9":("01110","10001","10001","01111","00001","00001","01110"),
" ":("00000",)*7, "-":("00000","00000","00000","11111","00000","00000","00000"),
"/":("00001","00010","00010","00100","01000","01000","10000"),
":":("00000","00100","00100","00000","00100","00100","00000"),
".":("00000","00000","00000","00000","00000","00110","00110"),
"!":("00100","00100","00100","00100","00100","00000","00100"),
}

def rgb(name):
    return PAL.get(name, name)

class Canvas:
    def __init__(self):
        self.p = bytearray(SW * SH * 3)

    def rect(self, x0, y0, x1, y1, c):
        c = rgb(c); a, b = max(0,int(y0*S)), min(SH,int(y1*S))
        l, r = max(0,int(x0*S)), min(SW,int(x1*S))
        if a >= b or l >= r: return
        row = bytes(c) * (r-l)
        for y in range(a,b):
            i = (y*SW+l)*3
            self.p[i:i+len(row)] = row

    def ellipse(self, x, y, rx, ry, c):
        c = rgb(c); xa=max(0,int((x-rx)*S)); xb=min(SW,int((x+rx)*S)+1)
        ya=max(0,int((y-ry)*S)); yb=min(SH,int((y+ry)*S)+1)
        if xa>=xb or ya>=yb:return
        for py in range(ya,yb):
            dy=(py/S-y)/ry
            if abs(dy)>1: continue
            dx=rx*(max(0,1-dy*dy)**.5)
            self.rect(max(x-rx,x-dx),py/S,min(x+rx,x+dx),py/S+1/S,c)

    def polygon(self, pts, c):
        c=rgb(c); pts=[(x*S,y*S) for x,y in pts]
        ymin=max(0,int(min(y for x,y in pts))); ymax=min(SH,int(max(y for x,y in pts))+1)
        for yy in range(ymin,ymax):
            xs=[]
            for i,(x1,y1) in enumerate(pts):
                x2,y2=pts[(i+1)%len(pts)]
                if (y1<=yy<y2) or (y2<=yy<y1):
                    xs.append(x1+(yy-y1)*(x2-x1)/(y2-y1))
            xs.sort()
            for i in range(0,len(xs)-1,2):
                self.rect(xs[i]/S,yy/S,xs[i+1]/S,(yy+1)/S,c)

    def line(self, x1,y1,x2,y2,w,c):
        n=max(1,int(max(abs(x2-x1),abs(y2-y1))*S/3))
        for i in range(n+1):
            t=i/n; self.ellipse(x1+(x2-x1)*t,y1+(y2-y1)*t,w/2,w/2,c)

    def rrect(self,x0,y0,x1,y1,r,c):
        self.rect(x0+r,y0,x1-r,y1,c); self.rect(x0,y0+r,x1,y1-r,c)
        for x in (x0+r,x1-r):
            for y in (y0+r,y1-r): self.ellipse(x,y,r,r,c)

    def text(self,x,y,s,scale,c):
        for ch in s.upper():
            glyph=FONT.get(ch,FONT[" "])
            for j,row in enumerate(glyph):
                for i,b in enumerate(row):
                    if b=="1": self.rect(x+i*scale,y+j*scale,x+(i+1)*scale,y+(j+1)*scale,c)
            x+=6*scale

    def png(self,path):
        # Box-average 2x2 samples using C-backed bytearray slices.
        out=bytearray()
        for y in range(H):
            out.append(0)
            a=(2*y)*SW*3; b=a+SW*3
            top=self.p[a:b]; bot=self.p[a+SW*3:b+SW*3]
            for x in range(W):
                i=x*6
                out.extend(((top[i]+top[i+3]+bot[i]+bot[i+3])//4,
                            (top[i+1]+top[i+4]+bot[i+1]+bot[i+4])//4,
                            (top[i+2]+top[i+5]+bot[i+2]+bot[i+5])//4))
        data=zlib.compress(bytes(out),9)
        def chunk(tag,payload):
            return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload)&0xffffffff)
        os.makedirs(os.path.dirname(path) or ".",exist_ok=True)
        with open(path,"wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")
            f.write(chunk(b"IHDR",struct.pack(">2I5B",W,H,8,2,0,0,0)))
            f.write(chunk(b"IDAT",data)); f.write(chunk(b"IEND",b""))

def draw_background(c):
    # Vertical wall gradient; row-wise spans keep the raster work bounded.
    for y in range(0,690,4):
        t=y/690
        col=tuple(int(a*(1-t)+b*t) for a,b in zip(PAL["cream"],PAL["wall2"]))
        c.rect(0,y,1024,y+4,col)
    c.rect(0,690,1024,1024,"floor")
    for y in range(730,1024,64):
        c.line(0,y,1024,y,5,"ink")
        for x in range((y//64%2)*100,1024,220): c.line(x,y,x-25,y+64,3,"wood2")
    # snowy open door and frame
    c.rrect(38,145,286,690,16,"ink"); c.rect(55,160,270,680,"night")
    c.rect(66,178,257,430,"blue")
    for x,y,r in [(88,210,3),(132,260,4),(218,193,3),(192,335,4),(105,370,3),(242,285,3)]:
        c.ellipse(x,y,r,r,"white")
    c.polygon([(66,390),(110,355),(148,390),(190,344),(257,398),(257,430),(66,430)],"snow")
    c.rect(55,430,270,680,"wood"); c.rect(65,440,260,675,"wood2")
    c.rrect(70,476,256,572,8,"cream"); c.text(82,489,"BACK IN 5",3,"ink")
    c.text(112,538,"CLOSED",3,"red")
    # shelves and jars
    c.rect(300,245,330,253,"wood"); c.rect(300,385,330,393,"wood")
    for x in (300,):
        c.rrect(x,195,x+34,244,6,"cream"); c.rect(x+5,210,x+29,238,"ginger")
        c.rect(x+8,187,x+26,197,"red")
    for x,col in ((300,"red"),):
        c.rrect(x,327,x+38,384,7,"cream"); c.rect(x+5,344,x+33,378,col)
    # oven glow, oven body, lit opening and visible trays
    c.ellipse(832,486,155,155,(104,57,34))
    c.rrect(680,278,970,640,20,"ink"); c.rrect(700,300,950,618,13,"wood")
    c.rrect(724,330,926,572,15,"gold"); c.rrect(742,350,908,554,10,"ginger")
    for yy in (405,482,535):
        c.rect(760,yy,890,yy+8,"ink")
        for xx in (778,812,846,880): c.ellipse(xx,yy-5,10,7,"gold")
    c.text(765,585,"OVEN",4,"cream")
    # wreath
    for i in range(12):
        import math
        a=i*math.pi/6
        x,y=338+40*math.cos(a),176+40*math.sin(a)
        c.ellipse(x,y,15,9,"green")
    c.ellipse(338,176,20,20,"red"); c.ellipse(331,169,5,5,"gold"); c.ellipse(345,169,5,5,"gold")
    # midnight clock
    c.ellipse(817,161,61,61,"ink"); c.ellipse(817,161,53,53,"cream")
    c.ellipse(817,161,4,4,"red")
    c.line(817,161,817,119,5,"ink"); c.line(817,161,852,161,5,"ink")
    c.text(785,222,"11:55",2,"ink")
    # festive string lights
    c.line(275,95,996,115,5,"green")
    for i,x in enumerate(range(310,981,56)):
        y=96+(x-275)*20/721
        c.line(x,y,x,y+16,3,"green")
        c.ellipse(x,y+24,11,13,"gold" if i%2==0 else "red")
    # chalkboard
    c.rrect(67,590,277,666,8,"ink"); c.rect(76,598,268,658,"green")
    c.text(83,604,"HUMAN OUT",3,"cream"); c.text(101,632,"PIES IN",3,"gold")

def draw_cat(c):
    ink = PAL["ink"]
    ginger = PAL["ginger"]
    cream = PAL["cream"]
    # curled tail, visible behind the body
    c.line(715, 674, 799, 704, 51, ink)
    c.line(719, 672, 796, 700, 39, ginger)
    c.line(770, 693, 783, 676, 9, PAL["gold"])
    c.line(789, 702, 798, 686, 9, PAL["gold"])
    c.ellipse(795, 694, 27, 25, ginger)
    # big body and cream belly
    c.ellipse(522, 563, 221, 220, ink)
    c.ellipse(522, 555, 210, 212, ginger)
    c.ellipse(526, 605, 132, 150, cream)
    # pointed ears behind head
    c.polygon([(355, 333), (347, 207), (444, 272), (490, 321)], ink)
    c.polygon([(572, 319), (642, 222), (671, 351), (631, 390)], ink)
    c.polygon([(371, 308), (367, 232), (432, 282), (458, 316)], PAL["red"])
    c.polygon([(595, 316), (637, 247), (651, 342), (626, 363)], PAL["red"])
    # head silhouette and warm highlight
    c.ellipse(510, 383, 190, 174, ink)
    c.ellipse(510, 375, 179, 164, ginger)
    c.ellipse(424, 316, 65, 43, (218, 129, 62))
    # forehead stripes
    for x, y, dx in ((430, 254, -10), (486, 238, 0), (543, 240, 9),
                     (590, 263, 17)):
        c.line(x, y, x + dx, y + 38, 12, PAL["wood"])
    # cheek stripes
    for x, y, dx in ((363, 369, 19), (370, 399, 20), (382, 428, 18),
                     (649, 369, -19), (644, 400, -20), (630, 428, -18)):
        c.line(x, y, x + dx, y + 9, 9, PAL["wood"])
    # wide eyes, caught looking directly at viewer
    c.ellipse(449, 365, 37, 45, cream)
    c.ellipse(566, 365, 37, 45, cream)
    c.ellipse(455, 371, 17, 25, PAL["dark"])
    c.ellipse(560, 371, 17, 25, PAL["dark"])
    c.ellipse(460, 361, 6, 7, PAL["white"])
    c.ellipse(565, 361, 6, 7, PAL["white"])
    c.line(427, 312, 451, 316, 5, PAL["ink"])
    c.line(569, 316, 593, 312, 5, PAL["ink"])
    # muzzle, nose, mouth, whiskers
    c.ellipse(505, 427, 72, 47, cream)
    c.ellipse(478, 421, 31, 24, PAL["white"])
    c.ellipse(532, 421, 31, 24, PAL["white"])
    c.polygon([(494, 404), (521, 404), (508, 423)], PAL["red"])
    c.line(508, 422, 508, 440, 5, ink)
    c.line(508, 440, 491, 450, 4, ink)
    c.line(508, 440, 525, 450, 4, ink)
    for y, end in ((414, 360), (430, 357), (446, 365)):
        c.line(469, y, end, y - 8, 3, ink)
        c.line(547, y, 622, y - 8, 3, ink)
    # tilted chef hat with dark piping and puffed crown
    c.polygon([(414, 285), (425, 230), (603, 246), (614, 300)], ink)
    c.polygon([(425, 278), (435, 236), (594, 251), (603, 292)], PAL["white"])
    c.ellipse(438, 222, 42, 38, ink)
    c.ellipse(474, 204, 46, 44, ink)
    c.ellipse(513, 209, 44, 43, ink)
    c.ellipse(552, 226, 43, 38, ink)
    c.ellipse(441, 219, 35, 32, PAL["white"])
    c.ellipse(476, 201, 39, 38, PAL["white"])
    c.ellipse(514, 206, 37, 37, PAL["white"])
    c.ellipse(551, 224, 36, 32, PAL["white"])
    c.line(426, 281, 606, 298, 9, PAL["white"])
    # apron bib and skirt; counter will cover the lower portion
    c.polygon([(423, 494), (602, 494), (652, 733), (381, 733)], ink)
    c.polygon([(435, 503), (589, 503), (631, 721), (400, 721)], PAL["red"])
    c.polygon([(436, 497), (588, 497), (594, 548), (431, 548)], PAL["red"])
    c.line(440, 507, 402, 547, 13, PAL["red"])
    c.line(585, 507, 623, 547, 13, PAL["red"])
    c.line(418, 690, 614, 690, 5, (213, 94, 69))
    # bright apron star
    c.polygon([(516, 571), (526, 594), (551, 596), (532, 612),
               (538, 637), (516, 623), (494, 637), (500, 612),
               (481, 596), (506, 594)], PAL["gold"])
    # paws rest low against the front of the body
    c.ellipse(422, 731, 51, 39, ink)
    c.ellipse(422, 724, 43, 32, ginger)
    c.ellipse(615, 731, 51, 39, ink)
    c.ellipse(615, 724, 43, 32, ginger)

def draw_counter(c):
    ink = PAL["ink"]
    ginger = PAL["ginger"]
    cream = PAL["cream"]

    # Counter shadow, broad honey top slab, paneled wooden front
    c.ellipse(510, 946, 460, 34, (22, 39, 34))
    c.rrect(59, 678, 966, 935, 15, ink)
    c.rrect(67, 686, 958, 926, 11, PAL["wood"])
    c.rect(72, 694, 953, 728, PAL["gold"])
    c.rect(72, 728, 953, 744, PAL["wood2"])
    for x in (91, 310, 529, 748):
        c.rect(x, 760, x + 196, 841, PAL["wood"])
        c.rrect(x, 752, x + 196, 842, 9, ink)
        c.rrect(x + 7, 759, x + 189, 835, 6, PAL["wood2"])
        c.line(x + 12, 827, x + 183, 827, 3, PAL["wood"])
    c.line(78, 746, 945, 746, 4, ink)

    # Flour dust and scattered paw prints on the worktop
    for x, y, r in ((225, 705, 3), (265, 715, 4), (312, 701, 3),
                    (442, 716, 3), (650, 706, 4), (811, 714, 3),
                    (927, 706, 3)):
        c.ellipse(x, y, r, r, PAL["white"])
    for x, y in ((456, 706), (632, 711), (896, 704)):
        c.ellipse(x, y, 10, 7, PAL["white"])
        for dx, dy in ((-8, -8), (0, -12), (8, -8), (12, -1)):
            c.ellipse(x + dx, y + dy, 3, 3, PAL["white"])

    # Big gingerbread person standing on a little tray
    c.ellipse(158, 705, 58, 8, ink)
    c.ellipse(158, 701, 53, 7, PAL["cream"])
    c.ellipse(158, 582, 31, 31, ink)
    c.ellipse(158, 579, 26, 26, ginger)
    c.line(158, 606, 158, 669, 37, ink)
    c.line(158, 606, 158, 666, 29, ginger)
    c.line(140, 620, 115, 650, 23, ink)
    c.line(140, 620, 115, 650, 17, ginger)
    c.line(176, 620, 201, 650, 23, ink)
    c.line(176, 620, 201, 650, 17, ginger)
    c.line(146, 672, 134, 699, 21, ink)
    c.line(146, 672, 134, 696, 15, ginger)
    c.line(170, 672, 182, 699, 21, ink)
    c.line(170, 672, 182, 696, 15, ginger)
    c.ellipse(149, 576, 4, 4, PAL["white"])
    c.ellipse(167, 576, 4, 4, PAL["white"])
    c.line(148, 592, 168, 592, 4, PAL["white"])
    for y in (620, 642, 661):
        c.ellipse(158, y, 5, 5, PAL["red"])

    # Four mince pies, their pastry bases sitting directly on the slab
    for x in (269, 322, 375, 428):
        c.ellipse(x, 706, 24, 8, ink)
        c.ellipse(x, 701, 22, 7, PAL["cream"])
        c.ellipse(x, 685, 21, 18, ink)
        c.ellipse(x, 683, 18, 15, PAL["gold"])
        c.ellipse(x, 681, 13, 10, PAL["ginger"])
        c.line(x - 9, 680, x + 9, 680, 3, cream)
        c.line(x, 674, x, 690, 3, cream)

    # Centre pastry box, sized for the full CAT-ERED label
    c.polygon([(456, 619), (632, 619), (642, 711), (448, 711)], ink)
    c.polygon([(463, 625), (625, 625), (634, 704), (456, 704)], cream)
    c.rect(458, 646, 632, 681, PAL["white"])
    c.rect(458, 642, 632, 647, PAL["red"])
    c.rect(458, 681, 632, 686, PAL["red"])
    c.text(475, 651, "CAT-ERED", 3, PAL["red"])
    c.ellipse(604, 694, 13, 9, PAL["red"])
    for dx, dy in ((-8, -8), (0, -11), (8, -8), (11, -1)):
        c.ellipse(604 + dx, 694 + dy, 3, 3, PAL["red"])

    # Christmas cake, with visible white icing and holly
    c.ellipse(850, 709, 80, 9, ink)
    c.rrect(779, 594, 921, 705, 14, ink)
    c.rrect(786, 600, 914, 700, 11, ginger)
    c.rrect(773, 578, 927, 621, 16, cream)
    for x, y in ((788, 615), (817, 621), (851, 616), (884, 622), (911, 612)):
        c.ellipse(x, y, 8, 12, cream)
    c.line(801, 674, 899, 674, 5, PAL["wood2"])
    c.polygon([(844, 590), (821, 574), (843, 580), (851, 559),
               (859, 581), (883, 574), (868, 593)], PAL["green"])
    for x, y in ((843, 579), (862, 580), (853, 568)):
        c.ellipse(x, y, 7, 7, PAL["red"])

    # Diagonal rolling pin on the worktop
    c.line(656, 712, 773, 667, 23, ink)
    c.line(656, 709, 773, 664, 15, PAL["wood2"])
    c.line(648, 712, 660, 707, 7, PAL["wood"])
    c.line(770, 665, 785, 659, 7, PAL["wood"])
    for x, y in ((690, 696), (724, 681), (751, 670)):
        c.ellipse(x, y, 3, 3, PAL["white"])

    # Short bent arms: outline underneath ginger fur
    c.line(435, 565, 411, 632, 49, ink)
    c.line(411, 632, 493, 617, 49, ink)
    c.line(435, 565, 411, 632, 37, ginger)
    c.line(411, 632, 493, 617, 37, ginger)
    c.ellipse(500, 615, 29, 24, ink)
    c.ellipse(500, 611, 23, 19, ginger)

    c.line(600, 565, 651, 621, 49, ink)
    c.line(651, 621, 704, 679, 49, ink)
    c.line(600, 565, 651, 621, 37, ginger)
    c.line(651, 621, 704, 679, 37, ginger)
    c.ellipse(704, 679, 29, 23, ink)
    c.ellipse(704, 675, 23, 18, ginger)

    # Toe lines and flour on both paws
    c.line(487, 614, 499, 615, 3, ink)
    c.line(495, 621, 507, 619, 3, ink)
    c.line(694, 678, 705, 673, 3, ink)
    c.line(700, 684, 711, 679, 3, ink)
    for x, y in ((486, 601), (496, 595), (507, 604), (515, 612),
                 (697, 660), (708, 655), (718, 666)):
        c.ellipse(x, y, 3, 3, PAL["white"])

    # Garland with berries and warm bulbs along the counter front
    c.line(91, 860, 934, 860, 10, PAL["green"])
    for x in range(111, 927, 43):
        c.ellipse(x, 854, 12, 7, PAL["leaf"])
        c.ellipse(x + 13, 866, 11, 7, PAL["green"])
        c.ellipse(x + 3, 848, 5, 5, PAL["red"])
        c.line(x + 21, 860, x + 21, 871, 3, PAL["gold"])
        c.ellipse(x + 21, 876, 5, 6, PAL["glow"])

    # Paw-print trail on the floor below the counter
    for x, y, r in ((174, 974, 9), (238, 958, 8), (298, 982, 7),
                    (357, 960, 6), (409, 986, 5)):
        c.ellipse(x, y, r, r * 0.72, PAL["wood2"])
        for dx, dy in ((-r, -r), (0, -r * 1.35), (r, -r)):
            c.ellipse(x + dx, y + dy, r * 0.38, r * 0.38, PAL["wood2"])


def main():
    c = Canvas()
    draw_background(c)
    draw_cat(c)
    draw_counter(c)
    c.png(os.environ.get("OUTPUT_PATH", "/output/entry.png"))


if __name__ == "__main__":
    main()

def main():
    c = Canvas()
    draw_background(c)
    draw_cat(c)
    draw_counter(c)
    c.png(os.environ.get("OUTPUT_PATH", "/output/entry.png"))


if __name__ == "__main__":
    main()
