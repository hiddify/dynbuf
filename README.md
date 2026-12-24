# dynbuf

Buffer sizes for Go network programs that follow the network and the free memory, like TCP's window.

A fixed buffer is wrong twice: too small for one fast connection, and too large for fifty slow ones. On an
iOS VPN (50 MB) or a small router, that ends the process.

- A buffer starts at 256 KB, or 64 KB when many share the memory.
- It doubles while it is what holds the connection back.
- It is halved on a slow network, where more would only wait.
- All connections share a part of the free memory. When it runs short, every buffer is halved.
- A connection that rests gives its share back.

No background goroutine, no dependencies, safe for parallel use. The package only decides *how much* to
buffer: the buffers stay yours.

## Use

```go
size := dynbuf.Shared.NewSize(1<<20, 1, dynbuf.Worth) // up to 1 MB
defer size.Close()

limit := size.Limit()              // how much to collect now
// ... collect and send n bytes ...
size.Sent(n, n == limit, took)     // it learns from how long that took
size.Rest()                        // nothing to send for a while
```

Linux and Android are read by themselves, containers too. Elsewhere, or with a limit of your own, call
`dynbuf.Shared.SetLimit` or `SetSource`; without them there is no limit but 64 MB for all buffers.

    go get github.com/hiddify/dynbuf

## Benchmark

The same VPN client runs three times with the same traffic, and only the buffers differ:

- **Fixed 1 MB**: every connection may always buffer 1 MB. Fast, but many connections need too much memory.
- **Fixed 256 KB**: every connection may always buffer 256 KB. Safe, but a single connection stays slow.
- **dynbuf**: every connection starts at 64 or 256 KB and grows or shrinks by itself.

What to look for: dynbuf should be about as fast as the better of the two, and stay left of the memory limit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="benchmark/speed-dark.svg">
  <img src="benchmark/speed-light.svg" alt="Speed of fixed 1 MB, fixed 256 KB and dynbuf; all numbers are in the table below">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="benchmark/memory-dark.svg">
  <img src="benchmark/memory-light.svg" alt="Peak memory of fixed 1 MB, fixed 256 KB and dynbuf; all numbers are in the table below">
</picture>

**What it shows**

- One download is 5 times as fast as with 1 MB and 18 times as fast as with 256 KB: its window grows to what
  the line carries.
- With 50 uploads both fixed sizes pass the limit and hundreds of connections break. With dynbuf none does.
- It is not better everywhere. Mostly slow uploads are about 15 % slower than with a fixed size, and it takes
  more memory than 256 KB where that makes it faster.

**The words in the charts**

| | |
|---|---|
| iPhone VPN, small router | The client runs on Linux with the memory limits Hiddify sets there: 43 MB and 36 MB. It is not a test on the devices themselves. |
| paused | An app that opened a download and stopped reading, like a paused video. Its data waits in memory. |
| mixed | 38 connections, each with its own top speed from 10 kbit/s to 100 Mbit/s, most of them slow. |
| connections broke | The memory ran out, and the client closed connections to survive. The tables say how many in 8 seconds. |
| peak memory | The most Go memory the client held at any moment, the test's own traffic included. |

<details>
<summary><b>All numbers</b></summary>

Speed of all connections together, the middle of three runs:

| Mbit/s, higher is better | Fixed 1 MB | Fixed 256 KB | dynbuf |
|---|---:|---:|---:|
| 1 download, nothing else running | 78 | 20 | 370 |
| 20 downloads, all at full speed | 1,513 | 396 | 1,416 |
| 10 downloads, 15 paused, the paused ones read nothing | 749 | 196 | 872 |
| 10 uploads, all at full speed | 245 | 244 | 243 |
| 50 uploads, all at full speed | 174 | 188 | 241 |
| 38 mixed downloads, 10 kbit/s to 100 Mbit/s each | 426 | 217 | 394 |
| 38 mixed uploads, 10 kbit/s to 100 Mbit/s each | 223 | 228 | 193 |
| 10 uploads, local network, no delay | 2,561 | 686 | 2,214 |
| 10 uploads, on a 50 Mbit/s line | 46 | 49 | 47 |
| 10 uploads, on a 5 Mbit/s line | 2 | 4 | 3 |
| Router: 38 mixed, both ways, 10 kbit/s to 100 Mbit/s each | 383 | 265 | 266 |
| Router: 10 uploads, all at full speed | 243 | 243 | 242 |

Peak memory, the highest of three runs. In brackets: connections that broke, the middle of three runs.

| MB, lower is better | Fixed 1 MB | Fixed 256 KB | dynbuf |
|---|---:|---:|---:|
| 1 download, nothing else running | 14 | 13 | 16 |
| 20 downloads, all at full speed | 28 | 19 | 24 |
| 10 downloads, 15 paused, the paused ones read nothing | 36 | 23 | 30 |
| 10 uploads, all at full speed | 36 | 24 | 28 |
| 50 uploads, all at full speed | 106 (483 broken) | 48 (450 broken) | 38 |
| 38 mixed downloads, 10 kbit/s to 100 Mbit/s each | 52 (9 broken) | 27 | 36 |
| 38 mixed uploads, 10 kbit/s to 100 Mbit/s each | 38 | 33 | 37 |
| 10 uploads, local network, no delay | 38 | 23 | 38 |
| 10 uploads, on a 50 Mbit/s line | 36 | 22 | 27 |
| 10 uploads, on a 5 Mbit/s line | 35 | 22 | 25 |
| Router: 38 mixed, both ways, 10 kbit/s to 100 Mbit/s each | 42 (24 broken) | 26 | 25 |
| Router: 10 uploads, all at full speed | 33 | 24 | 24 |

</details>

<details>
<summary><b>How it was measured</b></summary>

VLESS + XHTTP + TLS through the Hiddify core, client and server on one Linux machine with three processors each.
The round trip is 100 ms where nothing else is said. Each run is measured for 8 seconds. The machine did other
work too, so differences of a few percent mean nothing.

Uploads use this package. Downloads use its memory pool, with rules for HTTP/2 windows that are still in
[Hiddify](https://github.com/hiddify/hiddify-sing-box) and not part of the package yet.

The raw results are in [benchmark/xhttp.csv](benchmark/xhttp.csv). `python3 benchmark/chart.py` draws the charts
and prints the tables again.

</details>

## In other protocols: before and after

Ten downloads run while 15 other apps opened a download and stopped reading, like paused videos.

- **Before**: Hiddify with receive windows that do not look at the memory. The data of the paused apps fills the
  connection or the memory, and the running downloads stop.
- **After**: the windows share dynbuf's memory pool, and the related bugs we found on the way are fixed. An ended
  stream frees its data at once, small packets no longer keep a large buffer, and when the memory runs short,
  paused downloads are closed so that the others go on.

So this shows the whole change in Hiddify, not dynbuf alone.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="benchmark/protocols-speed-dark.svg">
  <img src="benchmark/protocols-speed-light.svg" alt="Speed before and after; all numbers are in the table below">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="benchmark/protocols-memory-dark.svg">
  <img src="benchmark/protocols-memory-light.svg" alt="Peak memory before and after; all numbers are in the table below">
</picture>

Hysteria2 with Chrome's fingerprint still passes the limit of the router by 1 MB, as Chrome promises the server a
large window at the start. yamux stays as it was on a small router. Uploads of Hysteria2 and TUIC are not changed.

<details>
<summary><b>All numbers</b></summary>

Speed of the ten downloads together, the middle of two runs (WireGuard: three), and the highest memory of all
runs. "Broke": connections were closed because the memory ran out.

| Mbit/s / peak memory | Before | After |
|---|---:|---:|
| Hysteria2 | 10 / 54 MB (broke) | 469 / 39 MB |
| Hysteria2, with Chrome's QUIC fingerprint | 5 / 46 MB (broke) | 613 / 38 MB |
| TUIC | 0 / 36 MB | 434 / 38 MB |
| XHTTP, over HTTP/3 | 105 / 84 MB (broke) | 503 / 37 MB |
| yamux, in VLESS | 128 / 30 MB | 353 / 40 MB |
| WireGuard | 120 / 63 MB | 267 / 35 MB |
| Router: Hysteria2 | 14 / 56 MB (broke) | 205 / 24 MB |
| Router: Hysteria2, with Chrome's QUIC fingerprint | 19 / 61 MB (broke) | 285 / 37 MB |
| Router: TUIC | 14 / 46 MB (broke) | 230 / 25 MB |
| Router: XHTTP, over HTTP/3 | 109 / 77 MB (broke) | 224 / 24 MB |
| Router: yamux, in VLESS | 126 / 25 MB | 127 / 25 MB |
| Router: WireGuard | 158 / 74 MB | 195 / 25 MB |

Raw results: [benchmark/protocols.csv](benchmark/protocols.csv), with single downloads, uploads and slow lines too.

</details>

## License

[MPL-2.0](LICENSE). Any program may use it; changes to these files must be published under the same licence.
