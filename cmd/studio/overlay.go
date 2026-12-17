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
func overlayHandler(w http.ResponseWriter,r *http.Request){
 if r.Header.Get("X-Studio-Render")!="1"{http.Error(w,"Invalid request",403);return}
 select{case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 r.Body=http.MaxBytesReader(w,r.Body,40<<20)
 if r.ParseMultipartForm(1<<20)!=nil{http.Error(w,"Invalid upload",400);return}
 defer r.MultipartForm.RemoveAll()
 dir,e:=os.MkdirTemp("","studio-overlay-");if e!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
 copyImage:=func(field,name string,limit int64)error{
  src,_,e:=r.FormFile(field);if e!=nil{return e};defer src.Close()
  dst,e:=os.Create(filepath.Join(dir,name));if e!=nil{return e}
  n,e:=io.Copy(dst,io.LimitReader(src,limit+1));ce:=dst.Close()
  if e!=nil{return e};if ce!=nil{return ce};if n>limit{return io.ErrShortWrite};return nil
 }
 if copyImage("image","source",30<<20)!=nil{http.Error(w,"Invalid source image",400);return}
 id:=r.FormValue("brand")
 if len(id)==0||len(id)>80{http.Error(w,"Invalid brand",400);return}
 data:=os.Getenv("STUDIO_DATA");if data==""{data="/data"}
 ctx,cancel:=context.WithTimeout(r.Context(),45*time.Second);defer cancel()
 profile,e:=exec.CommandContext(ctx,"python","-m","renderer.brands","--database",filepath.Join(data,"templates.sqlite3"),"get",id).Output()
 if e!=nil||!json.Valid(profile){http.Error(w,"Unknown brand",400);return}
 brand:=filepath.Join(dir,"brand.json")
 if os.WriteFile(brand,profile,0600)!=nil{http.Error(w,"Storage unavailable",500);return}
 output:=filepath.Join(dir,"branded.png")
 args:=[]string{"-m","renderer.overlay",filepath.Join(dir,"source"),output,"--brand",brand}
 for _,key:=range []string{"title","campaign","margin","safe-top","safe-bottom"}{
  v:=r.FormValue(key);if len(v)>200{http.Error(w,"Invalid option",400);return};if v!=""{args=append(args,"--"+key+"="+v)}
 }
 if len(r.MultipartForm.File["logo"])>0{
  if copyImage("logo","logo",5<<20)!=nil{http.Error(w,"Invalid logo",400);return}
  args=append(args,"--logo",filepath.Join(dir,"logo"))
 }
 if exec.CommandContext(ctx,"python",args...).Run()!=nil{http.Error(w,"Overlay failed; check image and settings",422);return}
 w.Header().Set("Content-Type","image/png");w.Header().Set("Cache-Control","no-store");http.ServeFile(w,r,output)
}
