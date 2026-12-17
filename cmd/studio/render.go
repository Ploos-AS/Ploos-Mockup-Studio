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

var renderSlots = make(chan struct{},1)

func renderHandler(w http.ResponseWriter,r *http.Request) {
 if r.Header.Get("X-Studio-Render") != "1" { http.Error(w,"Invalid request",403); return }
 select {case renderSlots <- struct{}{}: defer func(){<-renderSlots}(); default: http.Error(w,"Renderer busy",429);return}
 r.Body=http.MaxBytesReader(w,r.Body,64<<20)
 if err:=r.ParseMultipartForm(2<<20);err!=nil {http.Error(w,"Invalid upload",400);return}
 defer r.MultipartForm.RemoveAll()
 dir,err:=os.MkdirTemp("","studio-render-")
 if err!=nil {http.Error(w,"Temporary storage unavailable",500);return}
 defer os.RemoveAll(dir)
 for _,name:=range []string{"base","artwork"} {
  src,_,err:=r.FormFile(name)
  if err!=nil {http.Error(w,"Missing image",400);return}
  dst,err:=os.Create(filepath.Join(dir,name+".png"))
  if err!=nil {src.Close();http.Error(w,"Storage unavailable",500);return}
  n,copyErr:=io.Copy(dst,io.LimitReader(src,(30<<20)+1))
  closeErr:=dst.Close();src.Close()
  if copyErr!=nil||closeErr!=nil||n>30<<20 {http.Error(w,"Invalid image size",400);return}
 }
 var cfg struct {
  Width int `json:"canvas_width"`
  Height int `json:"canvas_height"`
  Quad [][2]float64 `json:"print_quad"`
 }
 if err:=json.Unmarshal([]byte(r.FormValue("template")),&cfg);err!=nil||cfg.Width<=0||cfg.Height<=0||cfg.Width>12000000/cfg.Height||len(cfg.Quad)!=4 {http.Error(w,"Invalid template",400);return}
 manifest,_:=json.Marshal(map[string]any{"schema_version":1,"canvas_width":cfg.Width,"canvas_height":cfg.Height,"print_quad":cfg.Quad,"assets":map[string]string{"base":"base.png"}})
 if err:=os.WriteFile(filepath.Join(dir,"template.json"),manifest,0600);err!=nil {http.Error(w,"Storage unavailable",500);return}
 ctx,cancel:=context.WithTimeout(r.Context(),45*time.Second);defer cancel()
 cmd:=exec.CommandContext(ctx,"python","-m","renderer",filepath.Join(dir,"template.json"),filepath.Join(dir,"artwork.png"),filepath.Join(dir,"result.png"),"--template")
 if err:=cmd.Run();err!=nil {http.Error(w,"Rendering failed; check image and print area",422);return}
 w.Header().Set("Content-Type","image/png")
 w.Header().Set("Cache-Control","no-store")
 http.ServeFile(w,r,filepath.Join(dir,"result.png"))
}
