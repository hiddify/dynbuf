// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

package dynbuf_test

import (
	"io"
	"net"
	"time"

	"github.com/hiddify/dynbuf"
)

// An upload that is sent in pieces: each is as large as the network and the memory allow.
func Example() {
	send := func(server net.Conn, app io.Reader) error {
		size := dynbuf.Shared.NewSize(1<<20, 1, dynbuf.Worth) // up to 1 MB
		defer size.Close()
		for {
			piece := make([]byte, size.Limit())
			n, err := app.Read(piece)
			if err != nil {
				return err
			}
			start := time.Now()
			if _, err = server.Write(piece[:n]); err != nil {
				return err
			}
			size.Sent(int32(n), n == len(piece), time.Since(start))
		}
	}
	_ = send
}

// A process that may use 50 MB, as a VPN on iOS.
func ExamplePool_SetLimit() {
	const limit = 50 << 20
	used := func() uint64 { return 20 << 20 } // as the program measures it
	dynbuf.Shared.SetLimit(limit, func() (free, spare uint64) {
		free = limit - min(limit, used())
		return free, free
	})
}
