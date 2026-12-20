package main

import (
 "context"
 "encoding/base64"
 "regexp"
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
 Pose string `json:"pose"`
 Garment string `json:"garment"`
 Color string `json:"color"`
 Scene string `json:"scene"`
 Identity string `json:"identity"`
 ReviewStatus string `json:"review_status"`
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
<h1>Virtual Fashion Studio</h1><p>Local model library · read-only preview</p>
<section>{{range .}}<article><small>{{.ID}}</small><h2><a href="/models?id={{.ID}}">{{.Name}}</a></h2><p>{{.Photos}} reference images · {{.Approved}} approved</p></article>{{else}}<p>No models registered. Use the model registry CLI to add your first identity.</p>{{end}}</section>
</body></html>`))

func modelsHandler(w http.ResponseWriter, r *http.Request) {
 select {case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 data:=os.Getenv("STUDIO_DATA");if data==""{data="/data"}
 ctx,cancel:=context.WithTimeout(r.Context(),10*time.Second);defer cancel()
 run:=func(action string, dest any, extra ...string) error {
  args:=append([]string{"-m","renderer.models","--database",filepath.Join(data,"templates.sqlite3"),action},extra...)
  out,err:=exec.CommandContext(ctx,"python",args...).Output()
  if err!=nil{return err};return json.Unmarshal(out,dest)
 }
 if digest:=r.URL.Query().Get("photo");digest!="" {
  if !regexp.MustCompile("^[0-9a-f]{64}$").MatchString(digest){http.Error(w,"Invalid photo",400);return}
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
   view:=struct {Identity modelIdentity; Description,Prompt string; Photos []modelPhoto}{Identity:i}
   var profile struct {Description,Prompt string}
   if run("get-profile",&profile,id)==nil {view.Description=profile.Description;view.Prompt=profile.Prompt}
   for _,p:=range photos {if p.Identity==id{view.Photos=append(view.Photos,p)}}
   w.Header().Set("Content-Type","text/html; charset=utf-8");w.Header().Set("Cache-Control","no-store");w.Header().Set("X-Content-Type-Options","nosniff")
   w.Header().Set("Content-Security-Policy","default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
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
 w.Header().Set("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
 modelsPage.Execute(w,cards)
}

var modelDetail = template.Must(template.New("detail").Parse(`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{{.Identity.Name}} · Virtual Fashion Studio</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}article{border:1px solid #ccc;padding:1rem;border-radius:10px}img{width:100%;height:260px;object-fit:contain;background:#eee}pre{white-space:pre-wrap;overflow-wrap:anywhere}.approved{color:#176b32}.rejected{color:#a32020}.pending{color:#805400}</style>
<a href="/models">All models</a><h1>{{.Identity.Name}}</h1><p>{{.Identity.ID}}</p><h2>Description</h2><pre>{{.Description}}</pre><h2>Canonical prompt</h2><pre>{{.Prompt}}</pre><h2>References</h2>
<section>{{range .Photos}}<article><img loading="lazy" src="/models?photo={{.Digest}}" alt="{{.Pose}} reference"><h3>{{.Pose}}</h3><p>{{.Garment}} · {{.Color}} · {{.Scene}}</p><strong class="{{.ReviewStatus}}">{{.ReviewStatus}}</strong></article>{{else}}<p>No reference images.</p>{{end}}</section></html>`))
