import subprocess,numpy as np,sys,json
F,B=sys.argv[1],sys.argv[2]; times=[float(t) for t in sys.argv[3:]]
def fr(p,t):
    r=subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",p,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(1920,1080,3).astype(int)
for t in times:
    a,b=fr(F,t),fr(B,t); d=np.abs(a-b).sum(2)>90
    d[:, :]=d; ys,xs=np.where(d[1100:1700])
    if len(ys)<50: print(t,'no caption pixels'); continue
    # drop outliers: use rows with >=8 changed px
    rows=np.where(d[1100:1700].sum(1)>=6)[0]+1100; cols=np.where(d[1100:1700].sum(0)>=3)[0]
    print(f"t={t:6.2f}  caption bbox y {rows.min()}-{rows.max()} (h {rows.max()-rows.min()+1})  x {cols.min()}-{cols.max()} (center {(cols.min()+cols.max())/2:.0f})")
