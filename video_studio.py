import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import subprocess,sys,shutil,threading,queue
from pathlib import Path
root=tk.Tk();root.title("Video Studio");root.geometry("760x550")
f=ttk.Frame(root,padding=20);f.pack(fill="both",expand=True);f.columnconfigure(1,weight=1)
src=tk.StringVar();dst=tk.StringVar();mode=tk.StringVar(value="영상 변환");fmt=tk.StringVar(value="mp4");res=tk.StringVar(value="원본");crf=tk.StringVar(value="23");start=tk.StringVar(value="0");end=tk.StringVar(value="10")
p=None;events=queue.Queue()
def suggest(*a):
    if src.get():
        x=Path(src.get());ext={"음원 추출":"mp3","프레임 추출":"png"}.get(mode.get(),fmt.get());dst.set(str(x.with_name(x.stem+"_output."+ext)))
def pick():
    x=filedialog.askopenfilename()
    if x:src.set(x);suggest()
def save():
    x=filedialog.asksaveasfilename(initialfile=Path(dst.get()).name,defaultextension=Path(dst.get()).suffix)
    if x:dst.set(x)
ttk.Label(f,text="VIDEO STUDIO",font=("Arial",24,"bold")).grid(row=0,columnspan=3,sticky="w",pady=12)
for i,(label,var,fn) in enumerate([("입력 영상",src,pick),("출력 파일",dst,save)],1):
    ttk.Label(f,text=label).grid(row=i,column=0,sticky="w",pady=5);ttk.Entry(f,textvariable=var).grid(row=i,column=1,sticky="ew");ttk.Button(f,text="찾기",command=fn).grid(row=i,column=2)
for i,(label,var,vals) in enumerate([("작업",mode,["영상 변환","영상 압축","영상 자르기","음원 추출","프레임 추출"]),("형식",fmt,["mp4","mkv","mov","webm"]),("해상도",res,["원본","1080","720","480"]),("CRF",crf,None),("시작 초",start,None),("종료 초",end,None)],3):
    ttk.Label(f,text=label).grid(row=i,column=0,sticky="w",pady=5)
    w=ttk.Combobox(f,textvariable=var,values=vals,state="readonly") if vals else ttk.Entry(f,textvariable=var);w.grid(row=i,column=1,sticky="ew")
mode.trace_add("write",suggest);fmt.trace_add("write",suggest)
def run():
    global p
    bundled=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/"ffmpeg.exe"
    exe=str(bundled) if bundled.is_file() else shutil.which("ffmpeg")
    try:
        x=Path(src.get());y=Path(dst.get());q=int(crf.get());s=float(start.get());e=float(end.get())
        if not exe or not x.is_file() or not dst.get() or y.exists() or not 0<=q<=51 or s<0:raise ValueError("입력, 출력 경로, FFmpeg 및 설정을 확인하세요.")
        a=[exe,"-n","-i",str(x)];m=mode.get()
        if m=="음원 추출":a+=["-vn","-c:a","libmp3lame"]
        elif m=="프레임 추출":a+=["-ss",str(s),"-frames:v","1","-update","1"]
        else:
            if m=="영상 자르기":
                if e<=s:raise ValueError("종료 시간은 시작 시간보다 커야 합니다.")
                a+=["-ss",str(s),"-t",str(e-s)]
            webm=y.suffix.lower()==".webm";a+=["-c:v","libvpx-vp9" if webm else "libx264","-crf",str(q),"-c:a","libopus" if webm else "aac"]
            if webm:a+=["-b:v","0"]
            if res.get()!="원본":a+=["-vf","scale=-2:"+res.get()]
        p=subprocess.Popen(a+[str(y)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0));job=p
    except (ValueError,OSError) as ex:messagebox.showerror("오류",str(ex));return
    go.config(state="disabled");bar.start();log.delete("1.0","end")
    def worker():
        for line in job.stdout:events.put(("log",line))
        events.put(("done",job.wait()))
    threading.Thread(target=worker,daemon=True).start()
def cancel():
    if p and p.poll() is None:p.terminate()
def poll():
    while not events.empty():
        k,v=events.get()
        if k=="log":log.insert("end",v);log.see("end")
        else:bar.stop();go.config(state="normal");log.insert("end","완료\n" if v==0 else "실패 또는 취소\n")
    root.after(100,poll)
go=ttk.Button(f,text="처리 시작",command=run);go.grid(row=9,column=1,sticky="ew");ttk.Button(f,text="취소",command=cancel).grid(row=9,column=2)
bar=ttk.Progressbar(f,mode="indeterminate");bar.grid(row=10,columnspan=3,sticky="ew",pady=8)
log=tk.Text(f,height=8);log.grid(row=11,columnspan=3,sticky="nsew");f.rowconfigure(11,weight=1)
root.protocol("WM_DELETE_WINDOW",lambda:(cancel(),root.destroy()))
root.after(100,poll);root.mainloop()
