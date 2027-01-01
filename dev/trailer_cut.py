# Puts the recorded parts together. usage: python3 dev/trailer_cut.py /tmp/rec out.mp4
import subprocess as sp, sys, numpy as np, wave, os
R,OUT=sys.argv[1:3]; SR=48000; T='/tmp/cut'; os.makedirs(T,exist_ok=True)
FONT=T+'/f.ttf'
# name, folder, sound, first picture, pictures, caption, fade in, fade out
S=[('menu','menu','menu.raw',0,94,'',6,0),('select','select','select.raw',0,244,'',0,0),('versus','versus','versus.raw',0,110,'',4,0),('entrance','entrance','entrance.raw',0,165,'',0,0),('fight','fight','fight.raw',0,330,'',0,0)]
S+=[(a,a+'/places',a+'/places.raw',0,90,n,3,0) for a,n in [('dojo','Dojo'),('factory','Factory'),('jungle','Jungle'),('pit','Underground'),('ruin','Ruined city'),('temple','Temple')]]
S+=[('power','power','power.raw',0,530,'',6,0),('ko','ko','ko.raw',0,330,'',0,0),('boss','boss','boss.raw',0,262,'',5,5),('outro','outro','outro.raw',0,130,'',10,20)]
film=os.path.join(os.path.dirname(__file__),'../public/film/assemble.mp4'); FN=int(188/24*30)
run=lambda *a:sp.run(['ffmpeg','-loglevel','error','-y',*map(str,a)],check=True)
E264=['-c:v','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p','-r','30']
run('-i',film,'-t',FN/30,'-vf',f'fps=30,scale=1280:720,fade=in:0:12,fade=out:{FN-6}:6','-an',*E264,T+'/00.mp4'); parts=[T+'/00.mp4']
run('-i',film,'-t',FN/30,'-ac',2,'-ar',SR,'-f','s16le',T+'/film.raw')
def snd(p,a,n):
    d=np.fromfile(p,np.int16).reshape(-1,2).astype(np.float32)/32768; i=int(a/30*SR); m=int(n/30*SR); d=d[i:i+m]; return np.pad(d,((0,m-len(d)),(0,0)))
A=[snd(T+'/film.raw',0,FN)]
for k,(n,d,s,a,c,cap,fi,fo) in enumerate(S,1):
    vf=[]
    if cap: vf.append(f"drawtext=fontfile={FONT}:text='{cap}':fontsize=54:fontcolor=white@0.95:x=56:y=h-112:shadowcolor=black@0.6:shadowx=2:shadowy=2:alpha='min(1,min(t/0.25,(3-t)/0.25))'")
    if fi: vf.append(f'fade=in:0:{fi}')
    if fo: vf.append(f'fade=out:{c-fo}:{fo}')
    q=f'{T}/{k:02d}.mp4'; run('-framerate',30,'-start_number',a,'-i',f'{R}/{d}/%04d.jpg','-frames:v',c,*(['-vf',','.join(vf)] if vf else []),*E264,q); parts.append(q); A.append(np.clip(snd(f'{R}/{s}',a,c)*{'outro':2.6,'select':1.5}.get(n,1),-1,1))
# each part's sound rings on a little and the next one comes in under it, so a cut never clicks
L=[len(x) for x in A]; out=np.zeros((sum(L),2),np.float32); at=0
for i,x in enumerate(A):
    x=x.copy(); r=min(int(.06*SR),len(x)); x[:r]*=np.linspace(0,1,r)[:,None]; f=int((1.2 if i==len(A)-1 else .5 if i==0 else .18)*SR); x[-f:]*=(np.linspace(1,0,f)**1.3)[:,None]; out[at:at+len(x)]+=x; at+=len(x)
w=wave.open(T+'/a.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out,-1,1)*32767).astype(np.int16).tobytes()); w.close()
open(T+'/l.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
run('-f','concat','-safe',0,'-i',T+'/l.txt','-i',T+'/a.wav','-c:v','libx264','-preset','slow','-crf','25','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-af','loudnorm=I=-15:TP=-1.5:LRA=11','-c:a','aac','-b:a','192k','-ar',SR,'-movflags','+faststart',OUT); print(sum(L)/SR,'s')
