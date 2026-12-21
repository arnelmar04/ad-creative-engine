import numpy as np,soundfile as sf,subprocess,re,json
B='.build/kids-pocket-microscope/'
v,sr=sf.read(B+'voice.wav'); nm,_=sf.read(B+'audio/mix-final.wav'); mx,_=sf.read(B+'audio/mix-music.wav')
if v.ndim>1: v=v.mean(1)
if nm.ndim>1: nm=nm.mean(1)
if mx.ndim>1: mx=mx.mean(1)
n=min(len(v),len(nm),len(mx)); v,nm,mx=v[:n],nm[:n],mx[:n]
mus=mx-nm; sfx=nm-v
print('sr',sr,'n',n/sr,'max |music-mix - nomusic-mix - music| sanity: music peak %.1f dBFS'%(20*np.log10(np.abs(mus).max())))
db=lambda x:20*np.log10(x+1e-12)
def band(x,lo=1000,hi=4000):
    X=np.fft.rfft(x*np.hanning(len(x))); f=np.fft.rfftfreq(len(x),1/sr); s=(f>=lo)&(f<=hi); return np.sqrt(np.sum(np.abs(X[s])**2))/len(x)*2
rows=[];h=sr//2
for i in range(0,n-h+1,h):
    vv,mm=v[i:i+h],mus[i:i+h]; vr=np.sqrt(np.mean(vv**2))
    if db(vr)<-45: continue                      # no speech in the window
    vb,mb=band(vv),band(mm); whole=db(vr)-db(np.sqrt(np.mean(mm**2)))
    rows.append((i/sr,db(vb)-db(mb),whole,db(vb),db(vr)))
rows=np.array(rows)
weak=rows[:,3]<-50   # engine definition (weak_band_db)
print('speech windows',len(rows),' weak-band windows',int(weak.sum()))
ok=rows[~weak]; i=np.argmin(ok[:,1]); print('1-4k voice-minus-music: worst %.1f dB at %.1f s; median %.1f; windows under 10 dB: %s'%(ok[i,1],ok[i,0],np.median(ok[:,1]),[round(t,1) for t in ok[ok[:,1]<10,0]]))
if weak.any():
    w=rows[weak]; j=np.argmin(w[:,2]); print('weak-band windows (whole-voice rule >=15 dB): worst %.1f dB at %.1f s; list %s'%(w[j,2],w[j,0],[(round(a,1),round(c,1),round(b,1)) for a,b,c,_,_ in w]))
# also report the 5 lowest band margins overall incl. any weak
o=np.argsort(rows[:,1])[:6]; print('lowest band margins (t, band dB, whole dB, voice band level):',[(round(rows[k,0],1),round(rows[k,1],1),round(rows[k,2],1),round(rows[k,3],1)) for k in o])
def lufs(x):
    sf.write('/tmp/_t.wav',x,sr); r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i','/tmp/_t.wav','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS',r[r.rindex('Summary'):]).group(1))
offs=[0,6.6667,13.5667,21.2667,28.6333,36.6667]
print('per line: voice LUFS (speech line only), music LUFS under it, voice-minus-music LU')
for k in range(5):
    a,b=int(offs[k]*sr),int(offs[k+1]*sr); lv,lm=lufs(v[a:b]),lufs(mus[a:b]); print(f'  line {k+1}: voice {lv:.1f}  music {lm:.1f}  gap {lv-lm:.1f}')
lm=lufs(mus[int(36.6667*sr):]); print('  end hold: music %.1f'%lm)
# cues: level of (mix_music - music) vs mix_nomusic around each cue
for t in [13.6,18.95,22.883,32.394,33.654,34.414,35.454,37.167]:
    a,b=int(t*sr),int((t+0.6)*sr); r0=np.sqrt(np.mean(nm[a:b]**2)); r1=np.sqrt(np.mean((mx[a:b]-mus[a:b])**2)); rs=np.sqrt(np.mean(sfx[a:b]**2))
    print('  cue %.2f: cue-stem level no-music %.2f dB, music mix %.2f dB (voice+cue w/o music), music in cue window %.1f dB under the cue'%(t,db(rs),db(np.sqrt(np.mean(((mx-mus-v)[a:b])**2))),db(rs)-db(np.sqrt(np.mean(mus[a:b]**2)))))
print('whole mix music-removed vs no-music max abs diff',np.abs(mx-mus-nm).max())
