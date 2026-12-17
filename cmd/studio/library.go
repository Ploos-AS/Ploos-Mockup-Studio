package main

import (
 "encoding/json"
 "net/http"
 "os"
 "os/exec"
 "bytes"
 "io"
 "encoding/base64"
)

func libraryHandler(w http.ResponseWriter,r *http.Request) {
 if r.Method=="POST" && r.Header.Get("X-Studio-Render")!="1" {http.Error(w,"Invalid request",403);return}
 select {case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 var input []byte
 if r.Method=="POST" {
  r.Body=http.MaxBytesReader(w,r.Body,44<<20)
  var err error
  input,err=io.ReadAll(r.Body)
  if err!=nil {http.Error(w,"Invalid upload",400);return}
 }
 cmd:=exec.CommandContext(r.Context(),"python","-m","renderer.library",r.Method,r.URL.Query().Get("id"))
 cmd.Stdin=bytes.NewReader(input)
 cmd.Env=os.Environ()
 out,err:=cmd.Output()
 if err!=nil {http.Error(w,"Library operation failed",400);return}
 if r.Method=="GET" && r.URL.Query().Get("id")!="" {
  var result struct {Image string `json:"image"`}
  if json.Unmarshal(out,&result)!=nil {http.Error(w,"Invalid library response",500);return}
  data,err:=base64.StdEncoding.DecodeString(result.Image)
  if err!=nil {http.Error(w,"Invalid image",500);return}
  w.Header().Set("Content-Type","image/png");w.Write(data);return
 }
 w.Header().Set("Content-Type","application/json")
 w.Header().Set("Cache-Control","no-store")
 w.Write(out)
}
