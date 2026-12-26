"""Four of the opening's tunes (README.md): pieces where the arpeggio is the music, as lists of register writes of the YM2610, a frame at a time.

    python docs/sound/arpeggios/arpeggios.py                writes the four scores beside this file, as they were delivered
    python docs/sound/arpeggios/arpeggios.py grid OUT       writes one in the form src/menu/make_jingle.py reads

Composed by Claude on the owner's words of 24 December 2026: arpeggios, a bit dark, that come in progressively; nothing
piercing in front. The picture's frames (1/59.186 s): sun 6-70, slides 86-122, E 98, N 121-156, FREEBIOS 156-195, gleam 198-222, logo held to 292.
The writer cannot hear: the pieces were measured, and chosen by the owner by ear. No sample. MIT licence, see ../../../LICENSE."""
import math,os,sys
N=292
CODE=(1,2,5,6);PORT=(0,0,1,1);OFF=(1,2,1,2);SLOT=(0,8,4,12)          # voices 0-3; op1..op4 -> register offsets
CAR={0:(3,),1:(3,),2:(3,),3:(3,),4:(1,3),5:(1,2,3),6:(1,2,3),7:(0,1,2,3)}
LEFT,RIGHT,BOTH=2,1,3
class Score:
    """Writes are kept as (frame, order, group, port, register, value) and given frame by frame as: keys off, first half, second half, keys on.
    A write that changes nothing is dropped (not the keys, not the pitch: its high byte is a latch)."""
    def __init__(s):
        s.w=[];s.patch=[None]*4;s.pan=[3]*4;s.live=[4]*4;s.reg(0,0,0x22,0);s.reg(0,0,7,0x3f)
        for c in CODE:s.reg(0,0,0x28,c,0)
    def reg(s,t,p,r,v,g=None):s.w.append((max(0,int(round(t))),len(s.w),(1+p) if g is None else g,p,r,int(v)&255))
    def lfo(s,t,rate):s.reg(t,0,0x22,8|rate)
    def load(s,t,v,P,pan=3,pms=0,ams=0):     # one voice prepared a frame: the BIOS player makes about 45 writes in one
        s.patch[v]=P;p,o=PORT[v],OFF[v];C=CAR[P['alg']];s.pan[v]=(pan,ams,pms)
        for i,(mul,dt,tl,ar,dr,sr,sl,rr) in enumerate(P['ops']):
            b=SLOT[i]+o
            for r,x in ((0x30,dt<<4|mul),(0x40,127 if i in C else tl),(0x50,ar),(0x60,dr),(0x70,sr),(0x80,sl<<4|rr)):s.reg(t,p,r+b,x)
        s.reg(t,p,0xb0+o,P['fb']<<3|P['alg']);s.reg(t,p,0xb4+o,pan<<6|ams<<4|pms)
    def side(s,t,v,pan):_,a,m=s.pan[v];s.reg(t,PORT[v],0xb4+OFF[v],pan<<6|a<<4|m)
    def tl(s,t,v,op,x):s.reg(t,PORT[v],0x40+SLOT[op]+OFF[v],max(0,min(127,int(round(x)))))
    def mul(s,t,v,op,mul,dt=0):s.reg(t,PORT[v],0x30+SLOT[op]+OFF[v],dt<<4|mul)
    def vol(s,t,v,a,only=None):             # attenuation of the carriers, in 0.75 dB steps, over the patch's own
        for i in CAR[s.patch[v]['alg']]:
            if (only is None or i in only) and i<s.live[v]:s.tl(t,v,i,s.patch[v]['ops'][i][2]+a)
    def dark(s,t,v,x):                      # the « filter »: the modulators' level, over the patch's own (more is darker)
        for i in range(4):
            if i not in CAR[s.patch[v]['alg']]:s.tl(t,v,i,s.patch[v]['ops'][i][2]+x)
    def pitch(s,t,v,m):
        f=440*2**((m-69)/12);b=max(0,min(7,int(m//12)-1));n=f*144*2**20/8e6/2**(b-1)
        while n>=2047 and b<7:b+=1;n/=2
        n=int(round(n));s.reg(t,PORT[v],0xa4+OFF[v],b<<3|n>>8);s.reg(t,PORT[v],0xa0+OFF[v],n&255)
    def on(s,t,v,m,a=None,dark=None,dur=None):
        if a is not None:s.vol(t,v,2*round(a/2))        # in steps of 1.5 dB: half the writes of a slow fade
        if dark is not None:s.dark(t,v,2*round(dark/2))
        s.reg(t,0,0x28,CODE[v],0);s.pitch(t,v,m);s.reg(t,0,0x28,0xf0|CODE[v],3)
        if dur:s.off(t+dur,v)
    def off(s,t,v):s.reg(t,0,0x28,CODE[v],0)
    def ramp(s,t0,t1,fn,step=1):
        t=t0
        while t<=t1:fn(t,(t-t0)/max(1,t1-t0));t+=step
    def chord(s,t,v,root,ratios,a=None,key=True,dts=(0,3,7,1)):    # a voice of pure sines (algorithm 7) as one chord: root is the note of ratio[0]
        for i in range(4):
            if i<len(ratios):s.mul(t,v,i,ratios[i],dts[i])
            if a is not None:s.tl(t,v,i,(s.patch[v]['ops'][i][2]+a) if i<len(ratios) else 127)
        s.live[v]=len(ratios);base=root-12*math.log2(ratios[0])
        if key:s.on(t,v,base)
        else:s.pitch(t,v,base)
    def hiss(s,t,c,vol,dur,per=4,rise=False):
        s.reg(t,0,6,per);s.w.append((int(t),len(s.w),1,0,7,-1-c));last=None
        for k in range(dur):
            x=int(round(vol*((k/dur)**1.5 if rise else (1-k/dur)**1.5)))
            if x!=last:s.reg(t+k,0,8+c,x);last=x
        s.reg(t+dur,0,8+c,0)
    def attack(s,t,v,ar):
        for i in range(4):s.reg(t,PORT[v],0x50+SLOT[i]+OFF[v],ar)
    def lines(s,frames=N):
        out=[];m=0x3f;now={};solo=os.environ.get('SOLO')        # SOLO=0..3 or p: one voice alone, to measure it (never for the delivered files)
        for t,i,g,p,r,v in sorted(s.w,key=lambda w:(w[0],w[2],w[1])):
            if t>=frames:continue
            if solo and r!=0x22:
                if r==0x28:
                    if solo=='p' or CODE[int(solo)]!=v&15:continue
                elif r>=0x30:
                    if solo=='p' or (p,r&3)!=(PORT[int(solo)],OFF[int(solo)]):continue
                elif solo!='p':continue
            if v<0:m&=~(8<<(-1-v));v=m
            keep=r==0x28 or 0xa0<=r<0xa8
            if not keep and now.get((p,r))==v:continue
            now[p,r]=v;out.append(f'{t} {p} {r:x} {v:x}')
        return out
def steps(t0,t1,step):
    k=0
    while True:
        t=int(math.floor(t0+k*step+.5))
        if t>=t1:return
        yield k,t;k+=1
#        op: mul dt tl ar dr sr sl rr
# Hollow (odd harmonics): a softer, woody arpeggio.
REED={'alg':4,'fb':3,'ops':[(2,0,38,31,12,5,3,7),(1,0,4,28,10,4,3,8),(2,0,40,31,12,5,3,7),(1,3,6,28,10,4,3,8)]}
# The distorted bass: heavy feedback into the note and its lower octave.
SUB ={'alg':4,'fb':6,'ops':[(1,0,30,31,10,4,3,7),(1,0,4,31,8,3,2,8),(1,0,34,31,10,4,3,7),(0,0,8,31,8,3,2,8)]}
# Pure sines: a chord in one voice, keyed once. The chip's own slow attack brings it in (about a second) and its slow release takes it away;
# between the two the chord changes under the held key, so a note common to two chords is really tied.
ORGAN={'alg':7,'fb':0,'ops':[(4,0,8,7,0,0,0,5),(5,3,8,7,0,0,0,5),(6,7,8,7,0,0,0,5),(8,1,10,7,0,0,0,5)]}

# The same, tighter: a sequencer's short notes.
TICK={'alg':4,'fb':6,'ops':[(1,0,36,31,15,7,4,8),(1,0,0,31,11,5,3,9),(1,0,40,31,15,7,4,8),(1,2,3,31,11,5,3,9)]}
# The same, rougher and made for the low octaves.
GRIT={'alg':4,'fb':6,'ops':[(1,0,32,31,11,5,3,7),(1,0,4,31,10,4,3,8),(2,0,40,31,12,5,3,7),(1,3,6,31,10,4,3,8)]}
# The first Grid's own voices (jingles.py), kept so that it is recognised; its chord of two notes is new: each pair of operators is one note.
PLUCK={'alg':4,'fb':5,'ops':[(1,1,40,31,13,8,5,8),(1,0,2,31,11,9,4,8),(2,5,46,31,14,9,6,8),(2,0,10,31,13,9,5,8)]}
BOOM={'alg':4,'fb':0,'ops':[(1,0,26,31,15,8,6,6),(1,0,8,31,12,10,3,6),(0,0,34,31,16,8,8,6),(1,0,16,31,13,11,3,6)]}
DYAD={'alg':4,'fb':3,'ops':[(2,3,60,31,0,0,0,5),(2,0,8,31,0,0,0,5),(3,7,60,31,0,0,0,5),(3,0,11,31,0,0,0,5)]}

def lattice():   # 6: B minor, 169 a minute. One line shared out note by note between left and right; G, E, then F sharp held back, and B.
    s=Score();s.load(0,0,TICK,LEFT);s.load(1,1,TICK,RIGHT);s.load(2,2,SUB,BOTH);s.load(3,3,ORGAN,BOTH)
    LP=[47,54,57,54];RP=[62,59,62,61]                                        # left B2 F#3 A3 F#3, right D4 B3 D4 C#4: together B D F# B A D F# C#
    for k,t in steps(9,243,5.25):
        i=(k+4)%8;b=min(1,(t-9)/147);end=0 if t<198 else (t-198)*.4;lift=2 if t in (156,198) else 0
        d=32*(1-b)**1.2-15+end*.8-2*lift;a=24*(1-b)**1.5+(0 if i%4==0 else 3)+end
        if k%2==0:s.on(t,0,LP[i//2] if t<240 else 47,a,d)
        elif 51<=t<219:s.on(t,1,RP[i//2],a+16*max(0,1-(t-51)/70),d+3)
    s.off(262,0);s.off(232,1)
    for t,m,a,d,n in ((72,43,18,12,38),(114,40,15,6,14),(135,40,13,6,14),                               # the bass: G, E,
                      (156,42,6,-4,15),(177,42,8,-2,14),(198,47,6,-4,15),(219,47,10,0,14),(240,47,14,8,30)):s.on(t,2,m,a,d,dur=n)   # F sharp, B
    s.chord(100,3,52,(8,9,12),a=10)                                           # behind: E, F sharp, B come in slowly and stay through the F sharp bar,
    s.chord(198,3,47,(2,3,4),key=False);s.off(226,3)                          # then E falls to B under the two held notes
    return s

def ember():     # 7: C sharp minor, six to the bar (two slow beats of three, 85 a minute). Two hollow voices turn the same chord against each other; every voice climbs a step at a time.
    s=Score();s.load(0,0,REED,LEFT);s.load(1,1,REED,RIGHT);s.load(2,2,SUB,BOTH);s.load(3,3,ORGAN,BOTH)
    TRI={9:(49,56,64),72:(49,57,64),114:(49,57,66),156:(51,59,66),198:(52,61,68)}   # C#m, A over C#, F#m over C#, B, C#m: no voice leaps
    for k,t in steps(9,236,7):
        lo,mi,hi=TRI[max(x for x in TRI if x<=t)];i=((t-30)//7)%3;b=min(1,(t-2)/154);end=0 if t<198 else (t-198)*.3;lift=2 if t==156 else 0
        d=26*(1-b)**1.2-8+end-2*lift;a=26*(1-b)**1.5+(0,4,2)[i]+end
        s.on(t,0,(lo,mi,hi)[i],a,d)
        if t>=72:s.on(t,1,(hi,lo,mi)[i],a+18*max(0,1-(t-72)/60)+1,d+2)
    s.on(240,0,49,10,12);s.on(240,1,56,11,14);s.off(258,0);s.off(258,1)     # the last word: C sharp and its fifth
    for t,m,a,d,n in ((30,37,24,14,38),(72,45,17,12,38),(114,42,15,6,16),(135,42,13,6,16),              # the bass: C sharp, A, F sharp,
                      (156,47,7,-4,17),(177,47,8,-2,16),(198,49,7,-4,17),(219,49,10,0,16),(240,49,13,8,30)):s.on(t,2,m,a,d,dur=n)   # B, C sharp
    s.chord(100,3,54,(10,12,15),a=10)                                         # behind: F sharp, A, C sharp come in slowly;
    s.chord(156,3,54,(3,4,5),key=False)                                       # A and C sharp rise a step to B and D sharp over the held F sharp;
    s.chord(198,3,56,(6,8,9),key=False);s.off(226,3)                          # F sharp and B rise a step to G sharp and C sharp under the held D sharp
    return s

def monolith():  # 8: D, with the dark second (E flat): slow and heavy, 85 a minute. Low notes grow twice as dense over a held D; E flat, then D.
    s=Score();s.load(0,0,GRIT,BOTH);s.load(1,1,GRIT,RIGHT);s.load(2,2,SUB,BOTH);s.load(3,3,ORGAN,BOTH)
    LINE=[(9,38),(20,38),(30,38),(41,45),(51,50),(62,45),(72,38),(83,45),(93,50),(104,53),(114,38),(125,46),          # D A D A | D A D F | D Bb ...
          (135,46),(140,50),(146,53),(151,58),(156,39),(167,46),(177,51),(182,55),(188,58),(193,55),                   # ... Bb D F Bb | Eb Bb Eb G Bb G
          (198,38),(209,45),(219,50),(230,57),(240,38)]                                                                  # D A D A | D
    for n,(t,m) in enumerate(LINE):
        b=min(1,(t-9)/147);end=0 if t<198 else (t-198)*.3;lift=2 if t in (156,198) else 0
        d=28*(1-b)**1.2-8+end-2*lift;a=22*(1-b)**1.5+end+(3 if 135<t<156 or t in (182,193) else 0)
        s.on(t,0,m,a,d)
        nxt=LINE[n+1][0] if n+1<len(LINE) else 999
        if t>=72 and nxt-t>6 and t<236:s.side(t+5,1,LEFT if n%2 else RIGHT);s.on(t+5,1,m+(12 if 156<=t<198 else 0),a+(8 if 156<=t<198 else 13),d+6)
    s.off(258,0);s.off(250,1)
    for t,m,a,d,n in ((30,38,18,8,30),(72,38,12,8,30),(114,38,8,8,30),(156,39,6,-4,36),(198,38,6,-4,36),(240,38,12,8,20)):s.on(t,2,m,a,d,dur=n)   # the bass: D, D, D, E flat, D
    s.chord(84,3,50,(10,12,15),a=11)                                          # behind: D, F, A come in slowly;
    s.chord(114,3,50,(5,6,8),key=False)                                       # A rises a half tone to B flat;
    s.chord(156,3,51,(4,5,6),key=False)                                       # D and F rise to E flat and G under the held B flat;
    s.chord(198,3,50,(2,3,4),key=False);s.off(226,3)                          # and it opens to D, A, D
    return s

def grid():      # 10: the first Grid reworked: its running bass, its answer, its ticks, its breath and its drum; no voice in front, one harmony (E minor).
    s=Score();s.lfo(0,3)
    s.load(0,0,PLUCK,BOTH);s.load(1,1,DYAD,LEFT,pms=2);s.load(2,2,BOOM,BOTH);s.load(3,3,PLUCK,RIGHT)
    SEQ=[28,40,35,43,28,45,35,43, 28,40,35,43,28,47,45,43]                   # E1 E2 B1 G2 E1 A2 B1 G2 | E1 E2 B1 G2 E1 B2 A2 G2: the old line's shape, its F and B flat gone
    for n,t in enumerate(range(2,255,7)):                                     # one grid from start to end; its half bar falls on 142 and its bar on 198
        i=(n+4)%16;k=min(1,(t-2)/140);fade=0 if t<198 else (t-198)*.42;m=SEQ[i] if t<254 else 28
        for op,x in ((0,50-32*k+fade),(2,54-34*k+fade)):s.tl(t,0,op,2*round(x/2))
        s.on(t,0,m,26*(1-k)**1.5+fade);s.off(t+5,0)
        if 30<t<236:                                                          # the same line answers, an octave above, from the other side; nearer after the drum
            for op,x in ((0,54-30*k+fade),(2,58-32*k+fade)):s.tl(t+3,3,op,2*round(x/2))
            s.on(t+3,3,m+12,(16 if t<142 else 9)+18*(1-k)+fade)
        if 76<t<198:s.hiss(t,2,7+2*(i%2),4,3)                                 # the ticks
    s.off(262,3)
    s.on(58,1,40,90);s.ramp(58,142,lambda t,k:(s.vol(t,1,2*round(26*(1-k)**1.4)),s.tl(t,1,0,54-32*k),s.tl(t,1,2,56-30*k)),4)   # E and B swell behind
    s.hiss(113,2,9,29,2,True)                                                 # the breath
    s.on(142,2,52,7);s.ramp(142,151,lambda u,k:s.pitch(u,2,28+24*(1-k)**3))  # the drum: soft, an E falling under the bass's own E
    for op,(m,d) in enumerate(((5,3),(5,0),(8,7),(8,0))):s.mul(142,1,op,m,d)  # E stays, B rises to C: the chord opens by one half tone
    s.pitch(142,1,52-12*math.log2(5));s.side(142,1,BOTH)
    for op,(m,d) in enumerate(((2,3),(2,0),(3,7),(3,0))):s.mul(198,1,op,m,d)  # and C falls back to B as the line starts its bar again: home
    s.pitch(198,1,40);s.off(226,1)
    return s
ALL={'lattice':('6-lattice',lattice),'ember':('7-ember',ember),'monolith':('8-monolith',monolith),'grid':('10-grid',grid)}
if __name__=='__main__':
    if len(sys.argv)==3:
        name,L=sys.argv[1],ALL[sys.argv[1]][1]().lines()
        L=[f'{t} {"AB"[int(p)]} {int(r,16):02X} {int(v,16):02X}' for t,p,r,v in (x.split() for x in L)]
        open(sys.argv[2],'w',newline='\n').write(f'; « {name} », made by docs/sound/arpeggios/arpeggios.py. MIT licence, see ../../LICENSE.\n'.replace('« ','').replace(' »','')+'\n'.join(L)+'\n')
    else:
        for stem,f in ALL.values():open(os.path.join(os.path.dirname(os.path.abspath(__file__)),stem+'.score'),'w',newline='\n').write('\n'.join(f().lines())+'\n')
