package main

import (
 "embed"
 "log"
 "net/http"
 "time"
 "os"
)

//go:embed index.html video.html
var assets embed.FS

func main() {
 addr := os.Getenv("STUDIO_ADDR")
 if addr == "" { addr = "127.0.0.1:8080" }
 mux := http.NewServeMux()
 registerIntegrationAPI(mux)
 mux.HandleFunc("GET /models",modelsHandler)
 mux.HandleFunc("POST /models",modelsHandler)
 mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, r *http.Request) {
  w.Header().Set("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src blob: data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
  w.Header().Set("X-Content-Type-Options","nosniff")
  w.Header().Set("Content-Type","text/html; charset=utf-8")
  data, err := assets.ReadFile("index.html")
  if err != nil { http.Error(w,"Editor unavailable",500); return }
  w.Write(data)
 })
 mux.HandleFunc("GET /video",func(w http.ResponseWriter,r *http.Request){
  w.Header().Set("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; media-src blob:; base-uri 'none'; frame-ancestors 'none'")
  w.Header().Set("X-Content-Type-Options","nosniff")
  w.Header().Set("Content-Type","text/html; charset=utf-8")
  data,e:=assets.ReadFile("video.html");if e!=nil{http.Error(w,"Unavailable",500);return};w.Write(data)
 })
 mux.HandleFunc("POST /api/video",videoHandler)
 mux.HandleFunc("POST /api/render",renderHandler)
 mux.HandleFunc("POST /api/batch",batchHandler)
 mux.HandleFunc("POST /api/social",socialHandler)
 mux.HandleFunc("GET /api/templates",libraryHandler)
 mux.HandleFunc("POST /api/templates",libraryHandler)
 mux.HandleFunc("GET /api/brands",brandsHandler)
 mux.HandleFunc("POST /api/brands",brandsHandler)
 mux.HandleFunc("POST /api/overlay",overlayHandler)
 mux.HandleFunc("POST /api/psd",psdHandler)
 mux.HandleFunc("GET /readyz",readyHandler)
 mux.HandleFunc("GET /healthz",func(w http.ResponseWriter,r *http.Request){w.Write([]byte("ok\n"))})
 server := &http.Server{Addr:addr,Handler:mux,ReadHeaderTimeout:5*time.Second,ReadTimeout:60*time.Second,WriteTimeout:120*time.Second,IdleTimeout:60*time.Second}
 log.Printf("Mockup Studio listening on %s",addr)
 log.Fatal(server.ListenAndServe())
}
