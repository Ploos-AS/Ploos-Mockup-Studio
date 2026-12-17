package main

import (
 "archive/zip"
 "context"
 "fmt"
 "io"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "strconv"
 "time"
)

func batchHandler(w http.ResponseWriter,r *http.Request) {
 if r.Header.Get("X-Studio-Render")!="1" {http.Error(w,"Invalid request",403);return}
 select {case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 r.Body=http.MaxBytesReader(w,r.Body,64<<20)
 if err:=r.ParseMultipartForm(1<<20);err!=nil {http.Error(w,"Invalid upload",400);return}
 defer r.MultipartForm.RemoveAll()
 files:=r.MultipartForm.File["artworks"]
 ids:=r.MultipartForm.Value["templates"]
 if len(files)==0||len(ids)==0||len(files)>10||len(ids)>5||len(files)*len(ids)>20 {http.Error(w,"Maximum 20 combinations, 10 artworks and 5 templates",400);return}
 dir,err:=os.MkdirTemp("","studio-batch-")
 if err!=nil {http.Error(w,"Storage unavailable",500);return}
 defer os.RemoveAll(dir)
 art:=filepath.Join(dir,"art")
 if os.Mkdir(art,0700)!=nil {http.Error(w,"Storage unavailable",500);return}
 for i,f:=range files {
  src,err:=f.Open();if err!=nil {http.Error(w,"Invalid artwork",400);return}
  dst,err:=os.Create(filepath.Join(art,fmt.Sprintf("%04d.png",i+1)))
  if err!=nil {src.Close();http.Error(w,"Storage unavailable",500);return}
  n,e:=io.Copy(dst,io.LimitReader(src,(30<<20)+1));ce:=dst.Close();src.Close()
  if e!=nil||ce!=nil||n>30<<20 {http.Error(w,"Invalid artwork size",400);return}
 }
 data:=os.Getenv("STUDIO_DATA");if data=="" {data="/data"}
 output:=filepath.Join(dir,"output")
 args:=[]string{"-m","renderer.batch","--database",filepath.Join(data,"templates.sqlite3"),"--artwork-dir",art,"--output",output}
 for _,id:=range ids {args=append(args,"--template",id)}
 ctx,cancel:=context.WithTimeout(r.Context(),90*time.Second);defer cancel()
 err=exec.CommandContext(ctx,"python",args...).Run()
 if ctx.Err()!=nil {http.Error(w,"Batch timed out",504);return}
 if err!=nil {if _,e:=os.Stat(filepath.Join(output,"manifest.json"));e!=nil {http.Error(w,"Batch failed",422);return}}
 archive:=filepath.Join(dir,"batch.zip")
 f,err:=os.Create(archive);if err!=nil {http.Error(w,"Storage unavailable",500);return}
 z:=zip.NewWriter(f)
 err=filepath.WalkDir(output,func(path string,d os.DirEntry,e error)error{
  if e!=nil{return e};if d.IsDir(){return nil}
  rel,e:=filepath.Rel(output,path);if e!=nil{return e}
  dest,e:=z.Create(filepath.ToSlash(rel));if e!=nil{return e}
  src,e:=os.Open(path);if e!=nil{return e};defer src.Close()
  _,e=io.Copy(dest,src);return e
 })
 ze:=z.Close();fe:=f.Close()
 if err!=nil||ze!=nil||fe!=nil {http.Error(w,"ZIP creation failed",500);return}
 w.Header().Set("Content-Type","application/zip")
 w.Header().Set("Content-Disposition","attachment; filename=batch.zip")
 w.Header().Set("X-Batch-Count",strconv.Itoa(len(files)*len(ids)))
 w.Header().Set("Cache-Control","no-store")
 http.ServeFile(w,r,archive)
}
