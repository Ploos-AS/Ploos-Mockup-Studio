package main

import (
 "crypto/sha256"
 "crypto/subtle"
 "encoding/json"
 "net/http"
 "os"
 "strings"
)

func integrationAuth(next http.HandlerFunc) http.HandlerFunc {
 return func(w http.ResponseWriter,r *http.Request){
  w.Header().Set("Cache-Control","no-store")
  w.Header().Set("X-Content-Type-Options","nosniff")
  token:=os.Getenv("STUDIO_API_TOKEN")
  if len(token)<32{http.Error(w,"Integration API disabled",503);return}
  supplied,ok:=strings.CutPrefix(r.Header.Get("Authorization"),"Bearer ")
  a,b:=sha256.Sum256([]byte(token)),sha256.Sum256([]byte(supplied))
  if !ok||subtle.ConstantTimeCompare(a[:],b[:])!=1{w.Header().Set("WWW-Authenticate","Bearer");http.Error(w,"Unauthorized",401);return}
  next(w,r)
 }
}

func capabilitiesHandler(w http.ResponseWriter,r *http.Request){
 w.Header().Set("Content-Type","application/json")
 json.NewEncoder(w).Encode(map[string]interface{}{
 "service":"ploos-mockup-studio","api_version":"1",
 "capabilities":[]string{"templates.read","brands.read","mockups.render","social.export","overlays.render"},
 "execution":"synchronous","publishing":false,
 })
}

func integrationWrite(next http.HandlerFunc) http.HandlerFunc {
 return integrationAuth(func(w http.ResponseWriter,r *http.Request){
  r.Header.Set("X-Studio-Render","1")
  next(w,r)
 })
}

func registerIntegrationAPI(mux *http.ServeMux){
 mux.HandleFunc("GET /api/v1/capabilities",integrationAuth(capabilitiesHandler))
 mux.HandleFunc("GET /api/v1/templates",integrationAuth(libraryHandler))
 mux.HandleFunc("GET /api/v1/brands",integrationAuth(brandsHandler))
 mux.HandleFunc("POST /api/v1/render",integrationWrite(renderHandler))
 mux.HandleFunc("POST /api/v1/social",integrationWrite(socialHandler))
 mux.HandleFunc("POST /api/v1/overlay",integrationWrite(overlayHandler))
}
