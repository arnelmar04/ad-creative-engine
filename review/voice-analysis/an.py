import numpy as np, librosa, subprocess, re, json, sys
SR=24000
def lufs(path,t0,t1):
    r=subprocess.run(["ffmpeg","-hide_banner","-nostats","-ss",str(t0),"-to",str(t1),"-i",path,"-af","ebur128","-f","null","-"],capture_output=True,text=True).stderr
    seg=r[r.rindex("Summary"):]; v=float(re.search(r"I:\s+(-?[\d.]+) LUFS",seg).group(1)); return v
out={}
for n in range(1,6):
    y,_=librosa.load(f"va/c{n}.wav",sr=SR)
    hop=240   # 10 ms
    f0,vf,vp=librosa.pyin(y,fmin=70,fmax=450,sr=SR,frame_length=2048,hop_length=hop)
    S=np.abs(librosa.stft(y,n_fft=1024,hop_length=hop))
    cen=librosa.feature.spectral_centroid(S=S,sr=SR)[0]
    rms=librosa.feature.rms(S=S,frame_length=1024,hop_length=hop)[0]; db=20*np.log10(rms+1e-9)
    sp=db>(db.max()-30)
    # high-frequency share (>4 kHz) of energy in speech frames
    fr=librosa.fft_frequencies(sr=SR,n_fft=1024); hf=(S[fr>4000]**2).sum(0)/(S**2).sum(0).clip(1e-12)
    t=np.arange(len(db))*hop/SR
    rows=[]
    for s in range(8):
        m=(t>=s)&(t<s+1); v=m&vf&~np.isnan(f0); q=m&sp
        rows.append(dict(sec=s,f0=(float(np.median(f0[v])) if v.sum()>8 else None),voiced=int(v.sum()),
                         cen=(float(np.median(cen[q])) if q.sum()>8 else None),hf=(float(np.median(hf[q])) if q.sum()>8 else None),
                         lufs=lufs(f"va/c{n}.wav",s,s+1) if q.sum()>8 else None,rmsdb=(float(np.median(db[q])) if q.sum()>8 else None)))
    allv=vf&~np.isnan(f0)&sp
    out[n]=dict(rows=rows,f0_med=float(np.median(f0[allv])),f0_p10=float(np.percentile(f0[allv],10)),f0_p90=float(np.percentile(f0[allv],90)),cen_med=float(np.median(cen[sp])),hf_med=float(np.median(hf[sp])),
                t=t.tolist() if False else None)
    np.save(f"va/c{n}_f0.npy",np.array([t,np.nan_to_num(f0,nan=0)*vf,cen,db,sp.astype(float),hf]))
json.dump(out,open("va/out.json","w"))
for n in range(1,6):
    o=out[n]; print("CLIP",n,"F0 median %.0f Hz (p10 %.0f p90 %.0f)  centroid median %.0f Hz  HF>4k share %.3f"%(o["f0_med"],o["f0_p10"],o["f0_p90"],o["cen_med"],o["hf_med"]))
    for r in o["rows"]:
        print("   s%d  F0 %s  centroid %s  HF>4k %s  loud %s"%(r["sec"],"%.0f"%r["f0"] if r["f0"] else " - ","%.0f"%r["cen"] if r["cen"] else " - ","%.3f"%r["hf"] if r["hf"] is not None else " - ","%.1f LUFS"%r["lufs"] if r["lufs"] else " - "))
