package main

import (
 "context"
 "io"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "strconv"
 "syscall"
 "time"
)

func videoHandler(w http.ResponseWriter,r *http.Request){
 if r.Header.Get("X-Studio-Render")!="1"{http.Error(w,"Invalid request",403);return}
 select{case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 r.Body=http.MaxBytesReader(w,r.Body,32<<20)
 if r.ParseMultipartForm(1<<20)!=nil{http.Error(w,"Invalid upload",400);return}
 defer r.MultipartForm.RemoveAll()
 files:=r.MultipartForm.File["images"]
 if len(files)<1||len(files)>5{http.Error(w,"Choose 1–5 images",400);return}
 dir,e:=os.MkdirTemp("","studio-video-");if e!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
 out:=filepath.Join(dir,"video.mp4")
 args:=[]string{"-m","renderer.video",out}
 for i,h:=range files{
  src,e:=h.Open();if e!=nil{http.Error(w,"Invalid image",400);return}
  path:=filepath.Join(dir,strconv.Itoa(i)+".img")
  dst,e:=os.Create(path);if e!=nil{src.Close();http.Error(w,"Storage unavailable",500);return}
  n,e:=io.Copy(dst,io.LimitReader(src,(10<<20)+1));ce:=dst.Close();src.Close()
  if e!=nil||ce!=nil||n>10<<20{http.Error(w,"Invalid image size",400);return}
  args=append(args,path)
 }
 for _,key:=range []string{"profile","seconds","motion","strength","transition","transition-seconds","mode","background","title","campaign","cta","website","text-color","end-seconds","qr-url"}{
  v:=r.FormValue(key)
  if len(v)>500{http.Error(w,"Invalid option",400);return}
  if v!=""{args=append(args,"--"+key+"="+v)}
 }
 ctx,cancel:=context.WithTimeout(r.Context(),100*time.Second);defer cancel()
 cmd:=exec.CommandContext(ctx,"python",args...)
 cmd.SysProcAttr=&syscall.SysProcAttr{Setpgid:true}
 cmd.Cancel=func()error{return syscall.Kill(-cmd.Process.Pid,syscall.SIGKILL)}
 cmd.WaitDelay=2*time.Second
 if cmd.Run()!=nil{http.Error(w,"Video export failed or timed out",422);return}
 w.Header().Set("Content-Type","video/mp4")
 w.Header().Set("Cache-Control","no-store")
 http.ServeFile(w,r,out)
}
