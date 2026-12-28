from kokoro_onnx import Kokoro
import soundfile as sf, numpy as np, json
k=Kokoro('../kokoro-v1.0.onnx','../voices-v1.0.bin')
S=[("This anchor is about to cut an internet cable.",.15),
("Almost everything you send across the ocean runs through a line as thick as a garden hose.",.18),
("A ship drags its anchor, it digs into the sand,",.04),
("and rips the cable apart.",.35),
("The light inside goes dark.",.2),
("So a repair ship sails out and lowers a giant hook.",.15),
("It drags the seabed, catches the broken end,",.06),
("and pulls it all the way up.",.2),
("On deck, crews join glass fibers as thin as a hair.",.2),
("In twenty twenty-five, they did this over a hundred and seventy times.",.15),
("Until the next anchor falls.",.5)]
out=[];t=0;m=[]
for s,g in S:
    a,sr=k.create(s,voice='am_fenrir',speed=1.1,lang='en-us')
    n=np.where(abs(a)>.01)[0];a=a[max(0,n[0]-600):n[-1]+1200]
    m.append([s,round(t,2),round(t+len(a)/sr,2)]);out.append(a);t+=len(a)/sr
    out.append(np.zeros(int(sr*g)));t+=int(sr*g)/sr
sf.write('voice.wav',np.concatenate(out),sr);json.dump(m,open('sent.json','w'));print(*m,t,sep='\n')
