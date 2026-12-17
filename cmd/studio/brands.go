package main

import (
 "context"
 "encoding/json"
 "io"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "time"
)

func brandsHandler(w http.ResponseWriter,r *http.Request){
 if r.Method=="POST" && r.Header.Get("X-Studio-Render")!="1"{http.Error(w,"Invalid request",403);return}
 select{case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 data:=os.Getenv("STUDIO_DATA");if data==""{data="/data"}
 args:=[]string{"-m","renderer.brands","--database",filepath.Join(data,"templates.sqlite3")}
 if r.Method=="POST"{
  r.Body=http.MaxBytesReader(w,r.Body,65536)
  b,e:=io.ReadAll(r.Body);if e!=nil||!json.Valid(b){http.Error(w,"Invalid profile",400);return}
  f,e:=os.CreateTemp("","brand-*.json");if e!=nil{http.Error(w,"Storage unavailable",500);return}
  defer os.Remove(f.Name())
  _,e=f.Write(b);ce:=f.Close();if e!=nil||ce!=nil{http.Error(w,"Storage unavailable",500);return}
  args=append(args,"add",f.Name())
 }else{args=append(args,"list")}
 ctx,cancel:=context.WithTimeout(r.Context(),10*time.Second);defer cancel()
 out,e:=exec.CommandContext(ctx,"python",args...).Output()
 if e!=nil{http.Error(w,"Brand operation failed (invalid or duplicate profile)",400);return}
 w.Header().Set("Content-Type","application/json");w.Header().Set("Cache-Control","no-store");w.Write(out)
}
