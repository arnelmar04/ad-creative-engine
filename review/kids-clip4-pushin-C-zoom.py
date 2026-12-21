"""Clip 4 push-in C (centre) from the 720x1280 SOURCE. Frames before the push-in are the base frames unchanged.
usage: zoomC.py source.mp4 base.mp4 map.npy out_seg.mp4 [crf]   (segment = base frames 638..858 = timeline 21.2667-28.6333)
window: width w(s)=585-(585-392)s, right edge x1(s)=640+(694-640)s^3, top y0(s)=240+(508-240)s, height=w*16/9; s=smoothstep((T-25.10)/1.6)"""
import subprocess,sys,numpy as np,cv2,json
S,BASE,MAP,OUT=sys.argv[1:5]; crf=sys.argv[5] if len(sys.argv)>5 else "0"
mp=np.load(MAP); N=221; W,H=1080,1920
src=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",S,"-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout,np.uint8).reshape(-1,1280,720,3)
rd=subprocess.Popen(["ffmpeg","-v","error","-ss",f"{638/30:.6f}","-i",BASE,"-frames:v",str(N),"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
wr=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","medium","-crf",crf,"-pix_fmt","yuv420p","-g","30","-r","30",OUT],stdin=subprocess.PIPE)
S0=21.2666667; log=[]
mp=np.maximum.accumulate(mp)
for i in range(N):
    f=np.frombuffer(rd.stdout.read(W*H*3),np.uint8).reshape(H,W,3); T=S0+i/30
    u=min(max((T-25.10)/1.6,0),1); s=u*u*(3-2*u)
    w=585-(585-392)*s; x1=640+(694-640)*s**3; x0=x1-w; h=w*16/9; y0=240+(508-240)*s; y1=y0+h
    assert x0>=0 and x1<=720 and y0>=0 and y1<=1280,(i,x0,x1,y0,y1)
    if u<=0: g=f
    else:
        z=W/w; M=np.array([[z,0,-x0*z],[0,z,-y0*z]],np.float64)
        g=cv2.warpAffine(src[mp[i]],M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
        # match the base's softness and grade (measured at the seam: blur sigma 2, offset -2.4/-1.6/-2.1 R,G,B)
        g=cv2.GaussianBlur(g,(0,0),2.0).astype(np.float32)+np.array([-2.4,-1.6,-2.1],np.float32); g=np.clip(g+0.5,0,255).astype(np.uint8)
    wr.stdin.write(np.ascontiguousarray(g).tobytes()); log.append(dict(i=i,T=round(T,4),k=int(mp[i]),s=round(s,4),x0=round(x0,2),x1=round(x1,2),y0=round(y0,2),y1=round(y1,2),w=round(w,2),h=round(h,2)))
wr.stdin.close(); wr.wait(); json.dump(log,open(OUT+".json","w"))
print("end window x %.1f-%.1f y %.1f-%.1f  (%.1fx%.1f)"%(log[-1]["x0"],log[-1]["x1"],log[-1]["y0"],log[-1]["y1"],log[-1]["w"],log[-1]["h"]))
