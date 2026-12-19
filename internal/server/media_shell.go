package server

import (
	"bytes"
	"errors"

	"github.com/snaraj/lidersea.com/internal/theme"
)

// stampMediaCapability adds a display hint to each already-validated theme
// variant. The browser can show an honest unavailable state without requesting
// every photo from a disabled pipeline. This grants no capability: only the
// server's media configuration controls whether a media route exists.
// Construction performs the work once; each variant's normal ETag includes it.
func stampMediaCapability(shells map[theme.Theme][]byte, enabled bool) error {
	state := "disabled"
	if enabled {
		state = "enabled"
	}
	// theme.Variants has established one complete root and inserted this exact
	// prefix. Matching that prefix also avoids confusing <html-widget> with it.
	needle := []byte("<html " + theme.Attribute + `="`)
	replacement := []byte("<html " + mediaCapabilityAttribute + `="` + state + `" ` + theme.Attribute + `="`)
	for selected, document := range shells {
		start := bytes.Index(document, needle)
		end := start + bytes.IndexByte(document[start:], '>')
		if bytes.Contains(document[start:end], []byte(mediaCapabilityAttribute)) {
			return errors.New("frontend root already declares the server-owned media capability")
		}
		shells[selected] = bytes.Replace(document, needle, replacement, 1)
	}
	return nil
}
