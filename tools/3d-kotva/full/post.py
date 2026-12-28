import numpy as np, soundfile as sf, subprocess, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import glob,sys
sr=48000; T=float(json.load(open('sent.json'))[-1][2])+.52; n=int(sr*T); rng=np.random.default_rng(2); t=np.arange(n)/sr
v,vs=sf.read('voice.wav'); v=np.interp(np.arange(int(len(v)*sr/vs))*vs/sr,np.arange(len(v)),v); voice=np.zeros(n); voice[:len(v)]=v
def filt(x,lo,hi):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); X*=1/(1+(f/hi)**4)*(1-1/(1+(f/max(lo,1))**4)); return np.fft.irfft(X,len(x))
N=rng.standard_normal(n)
amb=filt(N,40,260); amb/=abs(amb).max()
def at(x,t0,g):
    o=np.zeros(n); i=int(t0*sr); x=x[:n-i]; o[i:i+len(x)]=x; return o*g
def thud(f0,d,l=1.2): q=np.arange(int(l*sr))/sr; return np.sin(2*np.pi*(f0*q+18*(1-np.exp(-q*14))/14*1.5))*np.exp(-q*d)
def nb(l,lo,hi,d): q=np.arange(int(l*sr))/sr; x=filt(rng.standard_normal(len(q)),lo,hi); return x/abs(x).max()*np.exp(-q*d)
def clank(f): q=np.arange(int(.5*sr))/sr; return sum(np.sin(2*np.pi*f*r*q+r)*np.exp(-q*(9+4*r))/r for r in(1,1.47,2.09,2.76))*.4
E=[(a,b) for _,a,b in json.load(open('sent.json'))]; s=lambda k:E[k][0]; sn=s(3)+.33
mix=amb*.16
def fall(z):
    global mix
    mix+=at(thud(46,4),z,.9)+at(nb(1.4,60,900,3),z,.5)
fall(1.58)
for a,f in [(.1,410),(.45,380),(.85,440),(1.2,395),(1.6,330)]+[(s(2)+.4*k,360+(k*47)%90) for k in range(int((sn-s(2))/.4))]: mix+=at(clank(f),a,.16)
dr=filt(N,50,500); dr/=abs(dr).max(); mix+=dr*np.clip((t-s(2))/.6,0,1)*np.where(t<sn,1,np.exp(-(t-sn)*2.2))*.5*(t>s(2)-.1)
q0=sn-.62; mix+=np.sin(2*np.pi*(90*t+(t-q0)**2*70))*np.clip((t-q0)/.6,0,1)*(t<sn)*.22
mix+=at(nb(.35,900,9000,22),sn,.9)+at(thud(60,5),sn,.9)
for k in range(9): mix+=at(nb(.06,2500,9000,70),sn+.03+rng.random()*.5,.25)
z=s(4)+.45; mix+=at(thud(120,6,.8),z,.4)+at(nb(.5,300,3000,9),z,.2)              # svetlo zhasne
w=filt(N,150,1800); w/=abs(w).max(); mix+=w*((t>s(5)-.08)&(t<s(6)-.06))*(.55+.35*np.sin(t*2.2))*.45; mix+=at(nb(.9,200,4000,4),s(5)+1.75,.6)  # more, hak do vody
h=s(7)-.55; mix+=dr*((t>s(6)-.06)&(t<h))*.35; mix+=at(clank(300),h,.5)+at(thud(70,7),h,.5)
mix+=np.sin(2*np.pi*(55*t+4*(t-h)**2))*np.clip((t-h)/.3,0,1)*(t<s(8)-.1)*(t>h)*.16
z=s(8)+1.45; mix+=at(nb(.5,1500,12000,5)*np.sign(np.sin(2*np.pi*110*np.arange(int(.5*sr))/sr)),z,.55)+at(np.sin(2*np.pi*880*np.arange(sr)/sr)*np.exp(-np.arange(sr)/sr*4),z+.5,.16)
fall(s(10)-.08+1.55)
# music: tense pulse
m=np.zeros(n)
for k,b in enumerate(np.arange(0,T,.42)):
    q=np.arange(int(.4*sr))/sr; f=[55,55,65.4,49][int(b/1.68)%4]; m+=at((np.sin(2*np.pi*f*q)+.5*np.sin(4*np.pi*f*q)+.25*np.sin(6*np.pi*f*q))*np.exp(-q*7)*np.minimum(1,q*300),b,.3)
for f in (110,130.8,164.8): m+=.035*np.sin(2*np.pi*f*t+2*np.sin(2*np.pi*.3*t))
m*=np.where((t>sn)&(t<sn+.5),.2,1)
out=voice/abs(voice).max()*.8+mix*.45+m*.5; out=np.tanh(out*1.1)*.85; sf.write('mix.wav',out,sr)
if len(sys.argv)<2: sys.exit()
sent=json.load(open('sent.json')); caps=[]
for s,a,b in sent:
    w=s.rstrip('.').split(); g=[w[i:i+2] for i in range(0,len(w),2)]; tot=sum(len(' '.join(x))+1 for x in g); c=a
    for x in g: d=(b-a)*(len(' '.join(x))+1)/tot; caps.append((c,c+d,' '.join(x).upper())); c+=d
F=ImageFont.truetype(sys.argv[1],84)
def cap(s):
    L=Image.new('RGBA',(1080,220),(0,0,0,0)); d=ImageDraw.Draw(L); d.text((540,110),s,font=F,fill='white',anchor='mm',stroke_width=9,stroke_fill=(8,16,22)); return L
C=[(a,b,cap(s)) for a,b,s in caps]; fs=sorted(glob.glob('fr/*.jpg'))
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i','mix.wav','-c:v','libx264','-crf','17','-preset','slow','-pix_fmt','yuv420p','-af','loudnorm=I=-12:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','out.mp4'],stdin=subprocess.PIPE)
for i,f in enumerate(fs):
    im=Image.open(f).convert('RGB').resize((1080,1920),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2,60,2)); q=i/24
    for a,b,L in C:
        if a<=q<b: im.paste(L,(0,1230),L)
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait()
