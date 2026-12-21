import subprocess,numpy as np
def fr(p,t,ss=True):
    r=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.4f}","-i",p,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(1920,1080,3).astype(float)
F="../wtZ/output/kids-pocket-microscope/final/kids-pocket-microscope.mp4"; BASE="../wtP/.build/kids-pocket-microscope/graphics/assets/base.mp4"
S0=638/30
print("local t | caption-layer bbox (alpha>0.35)        | final err | A err | B err   (max abs pixel error of base*(1-a)+premult vs rendered, outside rendering noise ~ <12)")
for lt in [round(x*30)/30+0.004 for x in (1.0,2.7,3.6,4.1,4.55,5.0,5.4,6.2,7.0)]:
    K=fr("flat_black.mp4",lt); Wt=fr("flat_white.mp4",lt)
    a=np.clip(1-(Wt-K).mean(2)/255,0,1)        # alpha
    m=a>0.35; rows=np.where(m.sum(1)>=3)[0]; cols=np.where(m.sum(0)>=2)[0]
    bb=(int(rows.min()),int(rows.max()),int(cols.min()),int(cols.max())) if len(rows) else None
    res=[]
    for name,img,basef in (("final",fr(F,S0+lt),fr(BASE,S0+lt)),("A",fr("sample_A.mp4",lt),fr("segA.mp4",lt)),("B",fr("sample_B.mp4",lt),fr("segB.mp4",lt))):
        pred=basef*(1-a[...,None])+K; err=np.abs(pred-img).max(2); res.append(float(np.percentile(err,99.9)))
    print(f"{lt:4.2f}   | y {bb[0]}-{bb[1]} (h {bb[1]-bb[0]+1}) x {bb[2]}-{bb[3]}" if bb else f"{lt:4.2f}   | none", "|", " | ".join(f"{x:5.1f}" for x in res))
