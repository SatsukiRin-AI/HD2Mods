"""Timing preview only. The engine applies a separate spatial mix, filtering and limiting."""
from detonate import *
import wave,subprocess
def preview(p):
 blue='冥赤龙' in p.name
 report=json.loads(Path('work',p.stem+'.json').read_text(encoding='utf8'))
 with zipfile.ZipFile(p) as q:
  b=unpack(q,main)[sound.KEY][0]
 dr='em104' if blue else 'em050'
 bank=Path('work/audio',dr+'.bnk')
 bank.write_bytes(b[16:])
 mix=np.zeros((48000*10,2))
 pan=[0,-.48,-.5,0,0,.5,.48]if blue else [0,-.52,-.48,-.32,.52,.48,.32]
 end=0
 for j,item in enumerate(report['sound']):
  sample=item['slots'][0]
  wav=bank.with_suffix('.%d.wav'%sample)
  subprocess.run(['tools/vgmstream/vgmstream-cli.exe','-i','-s',str(sample+1),'-o',str(wav),str(bank)],stdout=subprocess.DEVNULL,check=True)
  with wave.open(str(wav),'rb') as f:
   assert f.getframerate()==48000 and f.getnchannels()==1
   a=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(float)
   i=item['delay_ms']*48
   mix[i:i+len(a)]+=a[:,None]*np.sqrt([.5-.5*pan[j],.5+.5*pan[j]])
   end=max(i+len(a),end)
 mix=mix[:end];mix*=28000/abs(mix).max()
 target=outdir/'试听'/('赤帝苍星.wav' if blue else '终结审判.wav')
 target.parent.mkdir(exist_ok=True)
 with wave.open(str(target),'wb')as f:
  f.setparams((2,2,48000,0,'NONE','none'));f.writeframes(mix.astype('<i2').tobytes())
 print(dr,end/48000,round(float(np.sqrt((mix**2).mean()))))
if __name__=='__main__':
 for p in outdir.glob('*.zip'):preview(p)
