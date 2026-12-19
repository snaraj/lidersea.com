package server

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"testing/fstest"

	"github.com/snaraj/lidersea.com/internal/media"
	"github.com/snaraj/lidersea.com/internal/testsupport"
	"github.com/snaraj/lidersea.com/internal/theme"
)

func TestMediaDisplayCapabilityFollowsOnlyServerConfiguration(t *testing.T) {
	t.Parallel()
	root := t.TempDir()
	identities := map[string]bool{}
	for _, enabled := range []bool{false, true} {
		cfg := Config{}
		state := "disabled"
		if enabled {
			cfg.Media = media.Config{Enabled: true, Root: root, MaxConcurrent: 1}
			state = "enabled"
		}
		handler := gatedHandler(t, cfg)
		for _, selected := range theme.Catalog {
			request := themedRequest(http.MethodGet, "/", string(selected))
			// Neither query parameters nor cookies can turn media serving on.
			request.URL.RawQuery = "media=enabled"
			request.Header.Add("Cookie", "portfolio-media=enabled")
			response := httptest.NewRecorder()
			handler.ServeHTTP(response, request)
			if response.Code != http.StatusOK || !strings.Contains(response.Body.String(), mediaCapabilityAttribute+`="`+state+`"`) {
				t.Fatalf("%s/%s: incorrect display capability: %s", state, selected, response.Body.String())
			}
			if strings.Count(response.Body.String(), mediaCapabilityAttribute) != 1 {
				t.Fatal("media display capability must occur exactly once")
			}
			etag := response.Header().Get("ETag")
			if etag == "" || identities[etag] {
				t.Fatal("theme and capability variants need distinct cache identities")
			}
			identities[etag] = true
			assertBaselineHeaders(t, "media capability", response)
			if response.Header().Get("Set-Cookie") != "" {
				t.Fatal("display capability must not introduce server cookies")
			}
		}
	}
}

func TestMediaDisplayCapabilityRejectsAnAmbiguousRoot(t *testing.T) {
	t.Parallel()
	assets := testsupport.FrontendFS()
	assets["index.html"] = &fstest.MapFile{Data: []byte(`<html data-portfolio-media="enabled"><head></head><body>fixture</body></html>`)}
	if _, err := NewSite(assets, Config{}); err == nil {
		t.Fatal("a frontend-supplied capability must not override the origin")
	}
}
