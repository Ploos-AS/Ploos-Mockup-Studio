package main

import (
 "context"
 "io"
 "encoding/base64"
 "regexp"
 "net/url"
 "strings"
 "encoding/json"
 "html/template"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "time"
)

type modelIdentity struct {
 ID string `json:"id"`
 Name string `json:"name"`
}

type modelPhoto struct {
 Digest string `json:"digest"`
 Provider string `json:"provider"`
 License string `json:"license"`
 ReviewNote string `json:"review_note"`
 Pose string `json:"pose"`
 Garment string `json:"garment"`
 Color string `json:"color"`
 Scene string `json:"scene"`
 Identity string `json:"identity"`
 ReviewStatus string `json:"review_status"`
}

type modelAudit struct {
 ID int64 `json:"id"`
 OccurredAt string `json:"occurred_at"`
 Action string `json:"action"`
 Digest string `json:"digest"`
 Details map[string]any `json:"details"`
}

type modelCard struct {
 ID, Name string
 Photos, Approved int
}

var modelsPage = template.Must(template.New("models").Parse(`<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Virtual Fashion Studio</title><style>
body{font:16px system-ui,sans-serif;margin:2rem auto;padding:0 1rem;max-width:1100px;color:#222;background:#fafafa}
nav{display:flex;gap:1rem}a{color:#1459a0}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1rem}
article{background:white;border:1px solid #ddd;border-radius:12px;padding:1rem}h2{margin:.3rem 0}small{color:#555}
</style></head><body><nav><a href="/">Mockup Studio</a><a href="/video">Video Studio</a></nav>
<h1>Virtual Fashion Studio</h1><p>Local model library</p><form method="post" action="/models?package=import" enctype="multipart/form-data"><input type="hidden" name="action" value="import-package"><label>Import character package <input type="file" name="package" accept=".zip,application/zip" required></label> <button>Import ZIP</button></form>
<form method="post" action="/models"><input type="hidden" name="action" value="add-identity"><label>Model ID <input name="identity" required pattern="[a-z0-9][a-z0-9_-]{0,63}" maxlength="64"></label> <label>Name <input name="name" required maxlength="500"></label> <button>Create model</button></form><section>{{range .}}<article><small>{{.ID}}</small><h2><a href="/models?id={{.ID}}">{{.Name}}</a></h2><p>{{.Photos}} reference images · {{.Approved}} approved</p></article>{{else}}<p>No models registered. Create your first identity above.</p>{{end}}</section>
</body></html>`))

func modelsHandler(w http.ResponseWriter, r *http.Request) {
 select {case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 data:=os.Getenv("STUDIO_DATA");if data==""{data="/data"}
 ctx,cancel:=context.WithTimeout(r.Context(),90*time.Second);defer cancel()
 run:=func(action string, dest any, extra ...string) error {
  args:=append([]string{"-m","renderer.models","--database",filepath.Join(data,"templates.sqlite3"),action},extra...)
  out,err:=exec.CommandContext(ctx,"python",args...).Output()
  if err!=nil{return err};return json.Unmarshal(out,dest)
 }
 if r.Method=="POST" {
  // Browser forms must originate from the same host; reject cross-site writes.
  origin,err:=url.Parse(r.Header.Get("Origin"))
  if err!=nil || origin.Host!=r.Host || (origin.Scheme!="http" && origin.Scheme!="https") || r.Header.Get("Sec-Fetch-Site")=="cross-site" {http.Error(w,"Invalid origin",403);return}
  if strings.HasPrefix(r.Header.Get("Content-Type"),"multipart/form-data") {
   limit:=int64(11<<20);if r.URL.Query().Get("package")=="import"{limit=257<<20};r.Body=http.MaxBytesReader(w,r.Body,limit)
   err:=r.ParseMultipartForm(1<<20)
   if r.MultipartForm!=nil{defer r.MultipartForm.RemoveAll()}
   if err!=nil{http.Error(w,"Invalid upload",400);return}
  }else{
   r.Body=http.MaxBytesReader(w,r.Body,160<<10)
   if r.ParseForm()!=nil{http.Error(w,"Invalid form",400);return}
  }
  if r.URL.Query().Get("package")=="import" {
   if r.PostForm.Get("action")!="import-package"{http.Error(w,"Invalid action",400);return}
   file,_,err:=r.FormFile("package");if err!=nil{http.Error(w,"Package required",400);return};defer file.Close()
   temp,err:=os.CreateTemp("","model-package-*");if err!=nil{http.Error(w,"Storage unavailable",500);return};defer os.Remove(temp.Name())
   n,err:=io.Copy(temp,io.LimitReader(file,(256<<20)+1));ce:=temp.Close()
   if err!=nil||ce!=nil||n==0||n>256<<20{http.Error(w,"Invalid package size",400);return}
   var result struct {Identity string `json:"identity"`}
   if run("import-package",&result,temp.Name())!=nil{http.Error(w,"Invalid or duplicate package",400);return}
   http.Redirect(w,r,"/models?id="+url.QueryEscape(result.Identity),http.StatusSeeOther);return
  }
  id:=r.PostForm.Get("identity")
  if !regexp.MustCompile("^[a-z0-9][a-z0-9_-]{0,63}$").MatchString(id){http.Error(w,"Invalid model ID",400);return}
  var args []string
  action:=r.PostForm.Get("action")
  switch action {
  case "add-identity":args=[]string{id,"--name="+r.PostForm.Get("name")}
  case "review-photo":
   digest:=r.PostForm.Get("digest")
   if !regexp.MustCompile("^[0-9a-f]{64}$").MatchString(digest){http.Error(w,"Invalid digest",400);return}
   var photos []modelPhoto
   if run("list-photos",&photos,"--identity="+id)!=nil{http.Error(w,"Model library unavailable",500);return}
   found:=false
   for _,p:=range photos{if p.Digest==digest{found=true;break}}
   if !found{http.NotFound(w,r);return}
   args=[]string{digest,"--status="+r.PostForm.Get("status"),"--note="+r.PostForm.Get("note")}
  case "import-photo":
   file,_,err:=r.FormFile("photo");if err!=nil{http.Error(w,"Reference image required",400);return};defer file.Close()
   temp,err:=os.CreateTemp("","model-reference-*");if err!=nil{http.Error(w,"Storage unavailable",500);return};defer os.Remove(temp.Name())
   n,err:=io.Copy(temp,io.LimitReader(file,(10<<20)+1));closeErr:=temp.Close()
   if err!=nil||closeErr!=nil||n==0||n>10<<20{http.Error(w,"Invalid image size",400);return}
   args=[]string{id,temp.Name()}
   for _,field:=range []string{"provider","license","garment","color","pose","scene"}{args=append(args,"--"+field+"="+r.PostForm.Get(field))}
  case "set-profile":args=[]string{id,"--description="+r.PostForm.Get("description"),"--prompt="+r.PostForm.Get("prompt")}
  default:http.Error(w,"Invalid action",400);return
  }
  for _,a:=range args {if strings.ContainsRune(a,0){http.Error(w,"Invalid field",400);return}}
  var result any
  if run(action,&result,args...)!=nil{http.Error(w,"Model operation failed (invalid or duplicate data)",400);return}
  http.Redirect(w,r,"/models?id="+url.QueryEscape(id),http.StatusSeeOther);return
 }
 if id:=r.URL.Query().Get("export");id!="" {
  if !regexp.MustCompile("^[a-z0-9][a-z0-9_-]{0,63}$").MatchString(id){http.Error(w,"Invalid identity",400);return}
  dir,err:=os.MkdirTemp("","model-export-*");if err!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
  path:=filepath.Join(dir,"package.zip")
  var result any
  if run("export-package",&result,id,path)!=nil{http.Error(w,"Export requires a profile and approved references within package limits",400);return}
  file,err:=os.Open(path);if err!=nil{http.Error(w,"Package unavailable",500);return};defer file.Close()
  w.Header().Set("Content-Type","application/zip");w.Header().Set("Content-Disposition","attachment; filename="+id+".zip");w.Header().Set("Cache-Control","no-store");w.Header().Set("X-Content-Type-Options","nosniff")
  io.Copy(w,file);return
 }
 if digest:=r.URL.Query().Get("photo");digest!="" {
  if !regexp.MustCompile("^[0-9a-f]{64}$").MatchString(digest){http.Error(w,"Invalid photo",400);return}
  if r.URL.Query().Get("mockup")=="1" {
   var photos []modelPhoto
   if run("list-photos",&photos)!=nil{http.Error(w,"Model library unavailable",500);return}
   var selected *modelPhoto
   for _,p:=range photos{if p.Digest==digest && p.ReviewStatus=="approved"{v:=p;selected=&v;break}}
   if selected==nil{http.Error(w,"Approved reference required",403);return}
   dir,err:=os.MkdirTemp("","model-mockup-*");if err!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
   path:=filepath.Join(dir,"source")
   var meta any
   if run("extract-photo",&meta,digest,path)!=nil{http.NotFound(w,r);return}
   out,err:=exec.CommandContext(ctx,"python","-c","from PIL import Image,ImageOps; import sys; ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB').save(sys.argv[2], 'PNG')",path,filepath.Join(dir,"base.png")).CombinedOutput()
   if err!=nil{_ = out;http.Error(w,"Image conversion failed",500);return}
   w.Header().Set("Content-Type","image/png");w.Header().Set("Cache-Control","no-store");w.Header().Set("X-Content-Type-Options","nosniff")
   http.ServeFile(w,r,filepath.Join(dir,"base.png"));return
  }
  if r.URL.Query().Get("original")=="1" {
   dir,err:=os.MkdirTemp("","model-original-*");if err!=nil{http.Error(w,"Storage unavailable",500);return};defer os.RemoveAll(dir)
   path:=filepath.Join(dir,"original")
   var meta struct {Format string `json:"format"`}
   if run("extract-photo",&meta,digest,path)!=nil{http.NotFound(w,r);return}
   mime:=map[string]string{"PNG":"image/png","JPEG":"image/jpeg","WEBP":"image/webp"}[meta.Format]
   if mime==""{http.Error(w,"Invalid image format",500);return}
   file,err:=os.Open(path);if err!=nil{http.Error(w,"Image unavailable",500);return};defer file.Close()
   w.Header().Set("Content-Type",mime);w.Header().Set("X-Content-Type-Options","nosniff");w.Header().Set("Cache-Control","no-store")
   w.Header().Set("Content-Security-Policy","default-src 'none'; sandbox")
   io.Copy(w,file);return
  }
  var result struct {Image string `json:"image"`}
  if run("thumbnail-photo",&result,digest)!=nil{http.NotFound(w,r);return}
  b,err:=base64.StdEncoding.DecodeString(result.Image);if err!=nil{http.Error(w,"Invalid thumbnail",500);return}
  w.Header().Set("Content-Type","image/jpeg");w.Header().Set("X-Content-Type-Options","nosniff");w.Header().Set("Cache-Control","no-store");w.Write(b);return
 }
 var identities []modelIdentity
 var photos []modelPhoto
 if run("list-identities",&identities)!=nil || run("list-photos",&photos)!=nil {http.Error(w,"Model library unavailable",500);return}
 if id:=r.URL.Query().Get("id");id!="" {
  for _,i:=range identities {if i.ID==id {
   view:=struct {Identity modelIdentity; Description,Prompt string; Photos []modelPhoto; Audit []modelAudit; AuditUnavailable bool}{Identity:i}
   var profile struct {Description,Prompt string}
   if run("get-profile",&profile,id)==nil {view.Description=profile.Description;view.Prompt=profile.Prompt}
   for _,p:=range photos {if p.Identity==id{view.Photos=append(view.Photos,p)}}
   if run("list-audit",&view.Audit,"--identity="+id)!=nil{view.AuditUnavailable=true}
   w.Header().Set("Content-Type","text/html; charset=utf-8");w.Header().Set("Cache-Control","no-store");w.Header().Set("X-Content-Type-Options","nosniff")
   w.Header().Set("Content-Security-Policy","default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
   modelDetail.Execute(w,view);return
  }}
  http.NotFound(w,r);return
 }
 cards:=make([]modelCard,0,len(identities))
 counts:=make(map[string]modelCard)
 for _,p:=range photos {c:=counts[p.Identity];c.Photos++;if p.ReviewStatus=="approved"{c.Approved++};counts[p.Identity]=c}
 for _,i:=range identities {c:=counts[i.ID];c.ID=i.ID;c.Name=i.Name;cards=append(cards,c)}
 w.Header().Set("Content-Type","text/html; charset=utf-8")
 w.Header().Set("Cache-Control","no-store")
 w.Header().Set("X-Content-Type-Options","nosniff")
 w.Header().Set("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
 modelsPage.Execute(w,cards)
}

var modelDetail = template.Must(template.New("detail").Parse(`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{.Identity.Name}} · Virtual Fashion Studio</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}article{border:1px solid #ccc;padding:1rem;border-radius:10px}img{width:100%;height:260px;object-fit:contain;background:#eee}pre{white-space:pre-wrap;overflow-wrap:anywhere}.approved{color:#176b32}.rejected{color:#a32020}.pending{color:#805400}</style>
<a href="/models">All models</a><h1>{{.Identity.Name}}</h1><p>{{.Identity.ID}}</p><p><a href="/models?export={{.Identity.ID}}">Export approved character package (ZIP)</a></p><form method="post" action="/models"><input type="hidden" name="action" value="set-profile"><input type="hidden" name="identity" value="{{.Identity.ID}}"><h2>Description</h2><textarea name="description" rows="5" style="width:100%" required maxlength="12000">{{.Description}}</textarea><h2>Canonical prompt</h2><textarea name="prompt" rows="8" style="width:100%" required maxlength="12000">{{.Prompt}}</textarea><p><button>Save profile</button></p></form><h2>References</h2><form method="post" action="/models" enctype="multipart/form-data"><input type="hidden" name="action" value="import-photo"><input type="hidden" name="identity" value="{{.Identity.ID}}"><fieldset><legend>Upload reference</legend><p><label>Image <input type="file" name="photo" accept="image/png,image/jpeg,image/webp" required></label></p><p><label>Provider <input name="provider" required maxlength="500" placeholder="Gemini"></label></p><p><label>License / rights <input name="license" required maxlength="500"></label></p><p><label>Garment <input name="garment" required maxlength="500"></label> <label>Color <input name="color" required maxlength="500"></label></p><p><label>Pose <input name="pose" required maxlength="500"></label> <label>Scene <input name="scene" required maxlength="500"></label></p><button>Upload for review</button></fieldset></form>
<section>{{range .Photos}}<article><img loading="lazy" src="/models?photo={{.Digest}}" alt="{{.Pose}} reference"><h3>{{.Pose}}</h3><p>{{.Garment}} · {{.Color}} · {{.Scene}}</p><strong class="{{.ReviewStatus}}">{{.ReviewStatus}}</strong><p>Provider: {{.Provider}}<br>Rights: {{.License}}</p><p>Review note: {{.ReviewNote}}</p>{{if eq .ReviewStatus "approved"}}<p><a href="/?model_photo={{.Digest}}&amp;model_id={{.Identity}}">Use in Template Editor</a></p>{{end}}<p><a href="/models?photo={{.Digest}}&amp;original=1" target="_blank" rel="noopener noreferrer">View original</a></p><form method="post" action="/models"><input type="hidden" name="action" value="review-photo"><input type="hidden" name="identity" value="{{.Identity}}"><input type="hidden" name="digest" value="{{.Digest}}"><label>Status <select name="status"><option value="pending" {{if eq .ReviewStatus "pending"}}selected{{end}}>Pending</option><option value="approved" {{if eq .ReviewStatus "approved"}}selected{{end}}>Approved</option><option value="rejected" {{if eq .ReviewStatus "rejected"}}selected{{end}}>Rejected</option></select></label><p><label>Review note <textarea name="note" required maxlength="500">{{.ReviewNote}}</textarea></label></p><button>Save review</button></form></article>{{else}}<p>No reference images.</p>{{end}}</section><h2>Activity history</h2><p>Latest 500 recorded events · UTC</p>{{if .AuditUnavailable}}<p role="alert">Activity history unavailable.</p>{{else}}<ol style="list-style:none;padding:0">{{range .Audit}}<li style="border-bottom:1px solid #ddd;padding:1rem 0;overflow-wrap:anywhere"><strong>{{.Action}}</strong> · <time datetime="{{.OccurredAt}}">{{.OccurredAt}}</time>{{if .Digest}}<p>Reference: <code>{{.Digest}}</code></p>{{end}}<dl>{{range $key,$value:=.Details}}<dt>{{$key}}</dt><dd>{{$value}}</dd>{{end}}</dl></li>{{else}}<li>No recorded activity yet.</li>{{end}}</ol>{{end}}</html>`))
