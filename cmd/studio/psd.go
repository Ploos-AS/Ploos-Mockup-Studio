package main
import (
 "context"
 "encoding/base64"
 "encoding/json"
 "io"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "time"
)
func psdHandler(w http.ResponseWriter,r *http.Request){
 if r.Header.Get("X-Studio-Render")!="1"{http.Error(w,"Invalid request",403);return}
 select{case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 r.Body=http.MaxBytesReader(w,r.Body,32<<20)
 dir,e:=os.MkdirTemp("","studio-psd-");if e!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
 path:=filepath.Join(dir,"input.psd")
 f,e:=os.Create(path);if e!=nil{http.Error(w,"Storage unavailable",500);return}
 _,e=io.Copy(f,r.Body);ce:=f.Close();if e!=nil||ce!=nil{http.Error(w,"Invalid upload",400);return}
 out:=filepath.Join(dir,"out")
 ctx,cancel:=context.WithTimeout(r.Context(),45*time.Second);defer cancel()
 if exec.CommandContext(ctx,"python","-m","renderer.psd_import",path,out,"--preview-only").Run()!=nil{http.Error(w,"PSD inspection failed",422);return}
 report,e:=os.ReadFile(filepath.Join(out,"inspection.json"));if e!=nil||!json.Valid(report){http.Error(w,"Invalid report",500);return}
 base,e:=os.ReadFile(filepath.Join(out,"base.png"));if e!=nil||len(base)>30<<20{http.Error(w,"Preview unavailable or too large",422);return}
 w.Header().Set("Content-Type","application/json");w.Header().Set("Cache-Control","no-store")
 json.NewEncoder(w).Encode(map[string]interface{}{"report":json.RawMessage(report),"image":base64.StdEncoding.EncodeToString(base)})
}
