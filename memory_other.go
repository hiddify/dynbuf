// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

//go:build !linux

package dynbuf

// The free memory is not known here: use SetLimit or SetSource, on iOS with os_proc_available_memory.

func systemMemory() (free uint64, known bool) { return 0, false }

func memoryLimit() (limit uint64, known bool) { return 0, false }
