"""Push-in on clip 4 picture only (base segment 21.2667-28.6333 s). usage: zoom.py base.mp4 out_seg.mp4 Z X0 Y0 T0 DUR [crf]
z(s)=1+(Z-1)*s, window x0=X0*s, y0=Y0*s, s=smoothstep((t-T0)/DUR). Window is inside the 1080x1920 picture at every frame (checked)."""
import subprocess,sys,numpy as np,cv2
base,out=sys.argv[1],sys.argv[2]; Z,X0,Y0,T0,DUR=map(float,sys.argv[3:8]); crf=sys.argv[8] if len(sys.argv)>8 else "10"
S,E=21.2666667,28.6333333; n=int(round((E-S)*30)); W,H=1080,1920
rd=subprocess.Popen(["ffmpeg","-v","error","-ss",f"{S:.6f}","-i",base,"-frames:v",str(n),"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
wr=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","medium","-crf",crf,"-pix_fmt","yuv420p","-g","30","-r","30",out],stdin=subprocess.PIPE)
log=[]
for i in range(n):
    f=np.frombuffer(rd.stdout.read(W*H*3),np.uint8).reshape(H,W,3); t=S+i/30
    u=min(max((t-T0)/DUR,0),1); s=u*u*(3-2*u); z=1+(Z-1)*s; x0=X0*s; y0=Y0*s; w=W/z; h=H/z
    assert x0>=-1e-6 and y0>=-1e-6 and x0+w<=W+1e-6 and y0+h<=H+1e-6,(i,x0,y0,w,h)
    if z==1: g=f
    else:
        M=np.array([[z,0,-x0*z],[0,z,-y0*z]],np.float64); g=cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
    wr.stdin.write(np.ascontiguousarray(g).tobytes()); log.append((round(t,3),round(z,4),round(x0,1),round(y0,1)))
wr.stdin.close(); wr.wait(); rd.stdout.close()
print("frames",n,"last window z %.3f x0 %.1f y0 %.1f w %.1f h %.1f"%(log[-1][1],log[-1][2],log[-1][3],W/log[-1][1],H/log[-1][1]))
