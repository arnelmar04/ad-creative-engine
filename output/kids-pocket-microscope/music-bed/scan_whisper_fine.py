import subprocess,requests,json,sys,time,os,re
src,out,t0,t1,L,step=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6])
res=[];s=t0
while s+L<=t1+1e-6:
    f=f"sl/{out}_{s:.2f}.flac"; subprocess.run(["ffmpeg","-v","error","-y","-ss",str(s),"-t",str(L),"-i",src,"-ac","1","-ar","16000",f],check=True)
    row={}
    for m in ("whisper-large-v3","whisper-large-v3-turbo"):
        for k in range(8):
            r=requests.post("https://api.groq.com/openai/v1/audio/transcriptions",files={"file":open(f,"rb")},data={"model":m,"response_format":"verbose_json","timestamp_granularities[]":"word","language":"en","temperature":"0"},timeout=120)
            if r.ok: row[m]=[(w["word"],round(w["start"]+s,2),round(w["end"]+s,2)) for w in r.json().get("words",[])]; break
            time.sleep(5+5*k)
    res.append((s,row)); s+=step
    a=" ".join(w[0] for w in row.get("whisper-large-v3",[])); b=" ".join(w[0] for w in row.get("whisper-large-v3-turbo",[]))
    print(f"{s-step:6.2f}-{s-step+L:6.2f} v3:{a!r:28.28} turbo:{b!r:28.28}",flush=True)
json.dump(res,open(out+".json","w"))
