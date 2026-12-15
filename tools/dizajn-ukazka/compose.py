import json, subprocess, sys, os
src, imgdir, out = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1080, 1920, 30
words = json.load(open(f'{src}/words.json'))
DUR = 24.52
# (image, start, end, move)
shots = [('01',0,2.25,'in'),('02',2.25,3.8,'in2'),('03',3.8,7.88,'right'),('04',7.88,9.67,'in'),
         ('05',9.67,11.41,'in2'),('06',11.41,14.6,'left'),('07',14.6,16.72,'in'),('09',16.72,18.87,'out'),
         ('08',18.87,22.09,'right'),('10',22.09,DUR,'in')]
nums = [(5.33,7.88,'27.8 mph'),(9.03,9.67,'30 mph'),(10.49,11.41,'35 mph'),(14.64,16.72,'5.95 s'),(17.37,18.87,'9.58 s')]
tmp = os.path.join(imgdir, 'seg'); os.makedirs(tmp, exist_ok=True)
segs = []
for i,(im,a,b,mv) in enumerate(shots):
    n = round((b-a)*FPS); 
    z = {'in':"1.0+0.12*on/%d"%n,'in2':"1.08+0.10*on/%d"%n,'out':"1.18-0.12*on/%d"%n}.get(mv,"1.12")
    x = {'right':"(iw-iw/zoom)*on/%d"%n,'left':"(iw-iw/zoom)*(1-on/%d)"%n}.get(mv,"(iw-iw/zoom)/2")
    y = "(ih-ih/zoom)/2"
    f = f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS}"
    p = f'{tmp}/{i:02d}.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-loop','1','-i',f'{imgdir}/{im}.png','-vf',f,'-frames:v',str(n),'-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',p],check=True)
    segs.append(p)
open(f'{tmp}/list.txt','w').write(''.join(f"file '{p}'\n" for p in segs))
def ts(t): h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h}:{m:02d}:{s:05.2f}"
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1
Style: Num,Inter ExtraBold,170,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,1,0,0,0,100,100,0,0,1,9,5,5,40,40,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# caption groups of up to 3 words, break at punctuation
groups, g = [], []
for w in words:
    g.append(w)
    if len(g)==3 or w['w'][-1] in '.,': groups.append(g); g=[]
if g: groups.append(g)
for gi,g in enumerate(groups):
    end_g = groups[gi+1][0]['s'] if gi+1<len(groups) else DUR
    for k,w in enumerate(g):
        e = g[k+1]['s'] if k+1<len(g) else end_g
        txt = ' '.join(("{\\c&H006BFF&}"+x['w'].upper()+"{\\c&HFFFFFF&}") if j==k else x['w'].upper() for j,x in enumerate(g))
        pop = "{\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}" if k==0 else ""
        ass += f"Dialogue: 1,{ts(w['s'])},{ts(e)},Cap,,0,0,0,,{{\\pos(540,1290)}}{pop}{txt}\n"
for a,b,t in nums:
    ass += f"Dialogue: 2,{ts(a)},{ts(b)},Num,,0,0,0,,{{\\pos(540,430)\\fscx40\\fscy40\\t(0,160,\\fscx112\\fscy112)\\t(160,260,\\fscx100\\fscy100)\\c&H006BFF&}}{t}\n"
open(f'{tmp}/subs.ass','w').write(ass)
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',f'{tmp}/list.txt','-i',f'{src}/mix.wav',
  '-vf',f"ass={tmp}/subs.ass",'-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],check=True)
print('ok')
