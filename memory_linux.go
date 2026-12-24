// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

package dynbuf

import (
	"bytes"
	"os"
	"strconv"
)

// systemMemory is the memory that is free: the system's, or what the container has left when that is less.
func systemMemory() (free uint64, known bool) {
	free, known = meminfo("MemAvailable:")
	if limit, used, limited := cgroup(); limited {
		if left := limit - min(limit, used); !known || left < free {
			return left, true
		}
	}
	return
}

// memoryLimit is the memory of the device, or of the container.
func memoryLimit() (limit uint64, known bool) {
	limit, known = meminfo("MemTotal:")
	if container, _, limited := cgroup(); limited && (!known || container < limit) {
		return container, true
	}
	return
}

func meminfo(name string) (n uint64, known bool) {
	content, _ := os.ReadFile("/proc/meminfo")
	n, known = field(content, name)
	return n << 10, known
}

// cgroup is the limit of the container and what it uses. The file cache is not used: the kernel gives it up.
func cgroup() (limit, used uint64, limited bool) {
	for _, files := range [][4]string{
		{"/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current", "/sys/fs/cgroup/memory.stat", "inactive_file"},
		{"/sys/fs/cgroup/memory/memory.limit_in_bytes", "/sys/fs/cgroup/memory/memory.usage_in_bytes", "/sys/fs/cgroup/memory/memory.stat", "total_inactive_file"},
	} {
		limit, isNumber := number(files[0])
		used, known := number(files[1])
		if !isNumber || !known || limit >= 1<<60 { // "max", or version 1's way to say so
			continue
		}
		stat, _ := os.ReadFile(files[2])
		cache, _ := field(stat, files[3])
		return limit, used - min(used, cache), true
	}
	return 0, 0, false
}

func number(file string) (uint64, bool) {
	content, err := os.ReadFile(file)
	if err != nil {
		return 0, false
	}
	n, err := strconv.ParseUint(string(bytes.TrimSpace(content)), 10, 64)
	return n, err == nil
}

// field is the number after name, at the start of a line.
func field(content []byte, name string) (uint64, bool) {
	for line := range bytes.Lines(content) {
		if fields := bytes.Fields(line); len(fields) > 1 && string(fields[0]) == name {
			n, err := strconv.ParseUint(string(fields[1]), 10, 64)
			return n, err == nil
		}
	}
	return 0, false
}
