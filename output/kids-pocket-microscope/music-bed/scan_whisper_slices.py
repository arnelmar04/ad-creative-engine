import subprocess,requests,json,sys,time,os
src,out,dur=sys.argv[1],sys.argv[2],float(sys.argv[3]); cache=f"{out}.json"
done={}
if os.path.exists(cache):
    for s,m,w,t in json.load(open(cache)):
        if w is not None: done[(s,m)]=(s,m,w,t)
starts=[i*3.0 for i in range(int((dur-6)//3)+2) if i*3.0<dur-1]
for s in starts:
    f=f"sl/{out}_{s:.0f}.flac"
    if not os.path.exists(f): subprocess.run(["ffmpeg","-v","error","-y","-ss",str(s),"-t","6","-i",src,"-ac","1","-ar","16000",f],check=True)
    for m in ("whisper-large-v3","whisper-large-v3-turbo"):
        if (s,m) in done: continue
        for k in range(8):
            r=requests.post("https://api.groq.com/openai/v1/audio/transcriptions",files={"file":open(f,"rb")},data={"model":m,"response_format":"verbose_json","timestamp_granularities[]":"word","language":"en","temperature":"0"},timeout=120)
            if r.ok:
                j=r.json(); done[(s,m)]=(s,m,[(w["word"],w["start"]+s,w["end"]+s) for w in j.get("words",[])],j.get("text","")); break
            time.sleep(float(r.headers.get("retry-after",5+5*k)) if r.status_code==429 else 5)
        else: print("FAILED",s,m,r.status_code,r.text[:100])
        json.dump(list(done.values()),open(cache,"w"))
by={}
for (s,m),(_,_,w,t) in done.items(): by.setdefault(s,{})[m]=t
for s in sorted(by): print(f"{s:6.1f}s | v3: {by[s].get('whisper-large-v3','').strip()!r:46.46} | turbo: {by[s].get('whisper-large-v3-turbo','').strip()!r:46.46}")
