package main
import("net/http";"net/http/httptest";"strings";"testing")
func TestIntegrationAuth(t *testing.T){
 mux:=http.NewServeMux();registerIntegrationAPI(mux)
 for _,tc:=range []struct{token,header string;want int}{{"","",503},{strings.Repeat("a",32),"",401},{strings.Repeat("a",32),"Bearer wrong",401},{strings.Repeat("a",32),"Bearer "+strings.Repeat("a",32),200}}{
 t.Setenv("STUDIO_API_TOKEN",tc.token)
 req:=httptest.NewRequest("GET","/api/v1/capabilities",nil);req.Header.Set("Authorization",tc.header)
 w:=httptest.NewRecorder();mux.ServeHTTP(w,req);if w.Code!=tc.want{t.Fatalf("got %d want %d",w.Code,tc.want)}
 }
}
