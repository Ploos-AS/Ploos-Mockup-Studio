package main
import("net/http";"os";"os/exec")
func readyHandler(w http.ResponseWriter,r *http.Request){
 dir:=os.Getenv("STUDIO_DATA");if dir==""{dir="/data"}
 f,e:=os.CreateTemp(dir,".ready-");if e!=nil{http.Error(w,"Storage unavailable",503);return}
 name:=f.Name();e=f.Close();removeErr:=os.Remove(name)
 if e!=nil||removeErr!=nil{http.Error(w,"Storage unavailable",503);return}
 if _,e=exec.LookPath("python");e!=nil{http.Error(w,"Renderer unavailable",503);return}
 w.Write([]byte("ready\n"))
}
