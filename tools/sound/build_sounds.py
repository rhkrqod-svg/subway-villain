# 소리 묶음 만들기: py build_sounds.py <타격음 폴더> <분위기음 폴더> <출력 폴더>
# 타격음은 한 파일(sfx.mp3)로 잇고 자리를 sfx.json에 적는다. 분위기음은 이음매가 없게 앞부분을 뒤에 덧붙인다.
import sys,json,wave,subprocess,pathlib
import numpy as np
A,B,O=map(pathlib.Path,sys.argv[1:4]);R=44100
def rd(f):
    p=subprocess.run(['ffmpeg','-v','error','-i',str(f),'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(p,'<f4').copy()
def wr(x,f,k):
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','1','-i','-','-c:a','libmp3lame','-b:a',k,str(f)],input=x.astype('<f4').tobytes(),check=True)
m={};out=[np.zeros(R//10,'f4')];t=len(out[0])
for f in sorted(A.glob('*.wav')):
    x=rd(f);pk=np.abs(x).max();q=np.where(np.abs(x)>pk*.012)[0];x=x[max(0,q[0]-60):q[-1]+200]   # 앞뒤 빈 곳을 잘라 바로 나게 한다
    x=x/pk*.8;n=min(400,len(x)//4);x[-n:]*=np.linspace(1,0,n)
    m.setdefault(f.stem.split('_')[0],[]).append([round(t/R,4),round(len(x)/R,4)]);out+=[x,np.zeros(R//12,'f4')];t+=len(x)+R//12
wr(np.concatenate(out),O/'sfx.mp3','96k');(O/'sfx.json').write_text(json.dumps(m,separators=(',',':')))
for f in sorted(B.glob('*.wav')):
    x=rd(f);r=np.sqrt((x**2).mean());x=np.clip(x*(.07/r),-.9,.9);wr(np.concatenate([x,x[:R//2]]),O/('amb-'+f.stem+'.mp3'),'48k');print(f.stem,len(x)/R)
