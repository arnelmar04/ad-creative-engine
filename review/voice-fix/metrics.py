import numpy as np, librosa, subprocess, re, json, sys
SR=24000
def load(p): return librosa.load(p,sr=SR,mono=True)[0]
def lufs(p):
    r=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",p,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    s=r[r.rindex("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+) LUFS",s).group(1)),float(re.search(r"Peak:\s+(-?[\d.]+) dBFS",s).group(1))
def met(y):
    hop=240
    f0,vf,_=librosa.pyin(y,fmin=70,fmax=450,sr=SR,frame_length=2048,hop_length=hop)
    S=np.abs(librosa.stft(y,n_fft=1024,hop_length=hop)); cen=librosa.feature.spectral_centroid(S=S,sr=SR)[0]
    db=20*np.log10(librosa.feature.rms(S=S,frame_length=1024,hop_length=hop)[0]+1e-9); sp=db>db.max()-30
    fr=librosa.fft_frequencies(sr=SR,n_fft=1024); hf=((S[fr>4000]**2).sum(0)/(S**2).sum(0).clip(1e-12))
    v=vf&~np.isnan(f0)&sp
    return float(np.median(f0[v])),float(np.median(cen[sp])),float(np.median(hf[sp]))
if __name__=="__main__":
    for n in sys.argv[1:]:
        y=load(n); f,c,h=met(y); l,p=lufs(n); print(f"{n}: F0 {f:.0f} Hz  centroid {c:.0f} Hz  HF>4k {h:.4f}  {l:.1f} LUFS  peak {p:.1f}")
