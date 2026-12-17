package main

import (
 "archive/zip"
 "context"
 "io"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "regexp"
 "time"
)

var socialPresets=map[string]bool{"pinterest-pin":true,"pinterest-square":true,"facebook-portrait":true,"facebook-square":true,"facebook-landscape":true,"facebook-story":true,"instagram-portrait":true,"instagram-square":true,"instagram-story":true}
var socialColor=regexp.MustCompile("^#[0-9a-fA-F]{6}$")

func socialHandler(w http.ResponseWriter,r *http.Request){
 if r.Header.Get("X-Studio-Render")!="1"{http.Error(w,"Invalid request",403);return}
 select{case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 r.Body=http.MaxBytesReader(w,r.Body,32<<20)
 if r.ParseMultipartForm(1<<20)!=nil{http.Error(w,"Invalid upload",400);return}
 defer r.MultipartForm.RemoveAll()
 presets:=r.MultipartForm.Value["presets"]
 mode,format,bg:=r.FormValue("mode"),r.FormValue("format"),r.FormValue("background")
 if len(presets)<1||len(presets)>9||(mode!="fit"&&mode!="crop")||(format!="png"&&format!="jpg")||!socialColor.MatchString(bg){http.Error(w,"Invalid options",400);return}
 seen:=map[string]bool{}
 for _,p:=range presets{if !socialPresets[p]||seen[p]{http.Error(w,"Invalid preset",400);return};seen[p]=true}
 dir,e:=os.MkdirTemp("","studio-social-");if e!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
 src,_,e:=r.FormFile("image");if e!=nil{http.Error(w,"Missing image",400);return};defer src.Close()
 input:=filepath.Join(dir,"source")
 f,e:=os.Create(input);if e!=nil{http.Error(w,"Storage unavailable",500);return}
 n,e:=io.Copy(f,io.LimitReader(src,(30<<20)+1));ce:=f.Close()
 if e!=nil||ce!=nil||n>30<<20{http.Error(w,"Invalid image size",400);return}
 ctx,cancel:=context.WithTimeout(r.Context(),90*time.Second);defer cancel()
 for _,p:=range presets{
  if exec.CommandContext(ctx,"python","-m","renderer.social",input,filepath.Join(dir,p+"."+format),"--preset",p,"--mode",mode,"--background",bg).Run()!=nil{http.Error(w,"Export failed",422);return}
 }
 if len(presets)==1{if format=="png"{w.Header().Set("Content-Type","image/png")}else{w.Header().Set("Content-Type","image/jpeg")};w.Header().Set("Cache-Control","no-store");http.ServeFile(w,r,filepath.Join(dir,presets[0]+"."+format));return}
 archive:=filepath.Join(dir,"social.zip")
 f,e=os.Create(archive);if e!=nil{http.Error(w,"Storage unavailable",500);return}
 z:=zip.NewWriter(f)
 for _,p:=range presets{
  name:=p+"."+format
  dest,e:=z.Create(name);if e!=nil{z.Close();f.Close();http.Error(w,"ZIP failed",500);return}
  in,e:=os.Open(filepath.Join(dir,name));if e!=nil{z.Close();f.Close();http.Error(w,"ZIP failed",500);return}
  _,e=io.Copy(dest,in);in.Close();if e!=nil{z.Close();f.Close();http.Error(w,"ZIP failed",500);return}
 }
 ze,fe:=z.Close(),f.Close();if ze!=nil||fe!=nil{http.Error(w,"ZIP failed",500);return}
 w.Header().Set("Content-Type","application/zip");w.Header().Set("Cache-Control","no-store");http.ServeFile(w,r,archive)
}
