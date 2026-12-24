// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

package dynbuf

import (
	"testing"

	"github.com/stretchr/testify/require"
)

func TestSystemMemory(t *testing.T) {
	free, known := systemMemory()
	require.True(t, known)
	limit, known := memoryLimit()
	require.True(t, known)
	require.Positive(t, free)
	require.LessOrEqual(t, free, limit)
}

func TestField(t *testing.T) {
	stat := []byte("total_inactive_file 1\ninactive_file 4096\n")
	n, known := field(stat, "inactive_file")
	require.True(t, known)
	require.EqualValues(t, 4096, n)
	_, known = field(stat, "active_file")
	require.False(t, known)
}
