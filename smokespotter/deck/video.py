import wave,subprocess as sp,os,pathlib,json
os.chdir('deck')
def ff(*a):sp.run(['ffmpeg','-loglevel','error','-y',*map(str,a)],check=True)
length=[]
for i in range(1,13):
 w=wave.open(f'n{i}.wav');length.append(w.getnframes()/w.getframerate())
fps=24
frames=[round(x/sum(length)*180*fps) for x in length]
frames[-1]+=4320-sum(frames)
sound=[];v=[]
for i,num in enumerate(frames,1):
 d=num/fps
 ff('-i',f'n{i}.wav','-af',f'atempo={length[i-1]/(d-1.15)},aresample=48000,adelay=370:all=1,apad','-t',d,f'a{i}.wav')
 sound.append(f"file 'a{i}.wav'")
 v+=[f"file 's{i}.png'",f"duration {d:.8f}"]
v.append("file 's12.png'")
for name,lines in [('sound',sound),('visual',v)]:pathlib.Path(name+'.txt').write_text('\n'.join(lines))
start=sum(frames[:9])/fps;end=start+frames[9]/fps
print(start,end,flush=True)
ff('-f','concat','-safe','0','-i','visual.txt','-i','../data/fire_demo.mp4','-f','concat','-safe','0','-i','sound.txt','-filter_complex',f'[0:v]fps=24,format=yuv420p[b];[1:v]fps=24,scale=816:460,setpts=PTS+{start}/TB[c];[b][c]overlay=x=78:y=230:enable=\'between(t,{start},{end-.04})\':eof_action=pass[out]','-map','[out]','-map','2:a','-t','180','-c:v','libx264','-preset','veryfast','-threads','4','-crf','18','-c:a','aac','-b:a','128k','-movflags','+faststart','../../EmberWatch.mp4')

