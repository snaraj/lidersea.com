package web_test

import (
	"crypto/sha256"
	"fmt"
	"io/fs"
	"net/http"
	"net/http/httptest"
	"regexp"
	"strings"
	"testing"
	"testing/fstest"

	"github.com/snaraj/lidersea.com/internal/server"
	"github.com/snaraj/lidersea.com/internal/theme"
	website "github.com/snaraj/lidersea.com/internal/web"
)

// This allowance belongs only to the owner's exact, unchanged artwork.
// A replacement requires a reviewed provenance/digest update, never a wider cap.
const (
	brandingBudget = 72 * 1024
	brandingSize   = 73024
	brandingDigest = "c308d3153ba88339aa36c541ef217341d24d43345283ae138b98e89482e5373b"
)

var brandingPath = regexp.MustCompile(`^assets/lidersea-logo-[A-Za-z0-9_-]{8,}\.png$`)
var brandingImage = regexp.MustCompile(`<img\b[^>]*\bsrc="(/assets/lidersea-logo-[A-Za-z0-9_-]{8,}\.png)"[^>]*>`)

// brandingAllowance never grants generic PNG or filename-only headroom.
// Absence, altered bytes and duplicate approved artwork all deny the build.
func brandingAllowance(assets fs.FS) (int, error) {
	count, size := 0, 0
	err := fs.WalkDir(assets, ".", func(path string, entry fs.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}
		if entry.IsDir() || !brandingPath.MatchString(path) {
			return nil
		}
		data, err := fs.ReadFile(assets, path)
		if err != nil {
			return err
		}
		if len(data) != brandingSize || fmt.Sprintf("%x", sha256.Sum256(data)) != brandingDigest {
			return fmt.Errorf("official branding bytes changed: %s", path)
		}
		count++
		size += len(data)
		return nil
	})
	if err != nil {
		return 0, err
	}
	if count != 1 || size > brandingBudget {
		return 0, fmt.Errorf("official branding count/size = %d/%d, want one exact asset within %d bytes", count, size, brandingBudget)
	}
	return size, nil
}

func TestBrandingAllowanceRejectsUnapprovedBytesPathsAndDuplicates(t *testing.T) {
	assets, err := website.FileSystem()
	if err != nil {
		t.Fatal(err)
	}
	matches, err := fs.Glob(assets, "assets/lidersea-logo-*.png")
	if err != nil || len(matches) != 1 {
		t.Fatalf("build the official logo first: paths=%v error=%v", matches, err)
	}
	data, err := fs.ReadFile(assets, matches[0])
	if err != nil {
		t.Fatal(err)
	}
	approved := "assets/lidersea-logo-12345678.png"
	valid := fstest.MapFS{approved: &fstest.MapFile{Data: data}}
	if size, err := brandingAllowance(valid); err != nil || size != brandingSize {
		t.Fatalf("approved artwork denied: size=%d error=%v", size, err)
	}
	changed := append([]byte(nil), data...)
	changed[len(changed)-1] ^= 1
	for name, candidate := range map[string]fstest.MapFS{
		"missing":    {},
		"altered":    {approved: &fstest.MapFile{Data: changed}},
		"truncated":  {approved: &fstest.MapFile{Data: data[:len(data)-1]}},
		"wrong path": {"assets/other-12345678.png": &fstest.MapFile{Data: data}},
		"unhashed":   {"assets/lidersea-logo.png": &fstest.MapFile{Data: data}},
		"duplicate": {
			approved:                            &fstest.MapFile{Data: data},
			"assets/lidersea-logo-87654321.png": &fstest.MapFile{Data: data},
		},
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := brandingAllowance(candidate); err == nil {
				t.Fatal("unapproved branding received extra bundle headroom")
			}
		})
	}
}

func TestOfficialBrandingIsServedWithoutMediaInEveryTheme(t *testing.T) {
	assets, err := website.FileSystem()
	if err != nil {
		t.Fatal(err)
	}
	// server.New uses the actual default configuration: no media root or PVC.
	handler, err := server.New(assets)
	if err != nil {
		t.Fatal(err)
	}
	var imagePath string
	for _, preference := range theme.Catalog {
		request := edgeRequest(http.MethodGet, "/")
		request.Header.Set("Cookie", theme.CookieName+"="+string(preference))
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		body := response.Body.String()
		if response.Code != http.StatusOK || !strings.Contains(body, `data-portfolio-media="disabled"`) {
			t.Fatalf("default shell is not media-disabled: status=%d", response.Code)
		}
		images := brandingImage.FindAllStringSubmatch(body, -1)
		if len(images) != 1 {
			t.Fatalf("theme %q has %d official fallback logos, want one", preference, len(images))
		}
		for _, attribute := range []string{`width="657"`, `height="73"`, `alt="LIDER SEA"`} {
			if !strings.Contains(images[0][0], attribute) {
				t.Errorf("theme %q logo lacks %s", preference, attribute)
			}
		}
		if imagePath != "" && imagePath != images[0][1] {
			t.Fatal("a reading theme substituted different branding")
		}
		imagePath = images[0][1]
	}
	response := httptest.NewRecorder()
	handler.ServeHTTP(response, edgeRequest(http.MethodGet, imagePath))
	if response.Code != http.StatusOK || response.Header().Get("Content-Type") != "image/png" {
		t.Fatalf("logo unavailable without media: status=%d type=%q", response.Code, response.Header().Get("Content-Type"))
	}
	if fmt.Sprintf("%x", sha256.Sum256(response.Body.Bytes())) != brandingDigest {
		t.Fatal("origin did not serve the unchanged official artwork")
	}
	assertServedFile(t, handler, imagePath, "public, max-age=31536000, immutable")
}
