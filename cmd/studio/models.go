package main

import (
 "context"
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
<section>{{range .}}<article><small>{{.ID}}</small><h2>{{.Name}}</h2><p>{{.Photos}} reference images · {{.Approved}} approved</p></article>{{else}}<p>No models registered. Use the model registry CLI to add your first identity.</p>{{end}}</section>
</body></html>`))

func modelsHandler(w http.ResponseWriter, r *http.Request) {
 select {case renderSlots<-struct{}{}:defer func(){<-renderSlots}();default:http.Error(w,"Studio busy",429);return}
 data:=os.Getenv("STUDIO_DATA");if data==""{data="/data"}
 ctx,cancel:=context.WithTimeout(r.Context(),10*time.Second);defer cancel()
 run:=func(action string, dest any) error {
  out,err:=exec.CommandContext(ctx,"python","-m","renderer.models","--database",filepath.Join(data,"templates.sqlite3"),action).Output()
  if err!=nil{return err};return json.Unmarshal(out,dest)
 }
 var identities []modelIdentity
 var photos []modelPhoto
 if run("list-identities",&identities)!=nil || run("list-photos",&photos)!=nil {http.Error(w,"Model library unavailable",500);return}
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
