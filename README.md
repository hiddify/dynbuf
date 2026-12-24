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

## Measured

VLESS + XHTTP + TLS through the Hiddify core, on Linux with the memory limit of an iPhone (43 MB) or a small
router (36 MB), and a round trip of 100 ms where nothing else is said. Speed in Mbit/s (the middle of three
runs) / highest memory of all runs / broken connections.

| | Fixed 1 MB | Fixed 256 KB | dynbuf |
|---|---|---|---|
| 1 download | 78 / 14 MB | 20 / 13 MB | 370 / 16 MB |
| 20 downloads | 1513 / 28 MB | 396 / 19 MB | 1416 / 24 MB |
| 10 downloads beside 15 paused | 749 / 36 MB | 196 / 23 MB | 872 / 30 MB |
| 10 uploads, local network | 2561 / 38 MB | 686 / 23 MB | 2214 / 38 MB |
| 10 uploads | 245 / 36 MB | 244 / 24 MB | 243 / 28 MB |
| 50 uploads | 174 / 106 MB / 483 broken | 188 / 48 MB / 450 broken | 241 / 38 MB |
| 38 mostly slow downloads | 426 / 52 MB / 9 broken | 217 / 27 MB | 394 / 36 MB |
| 38 mostly slow uploads | 223 / 38 MB | 228 / 33 MB | 193 / 37 MB |
| 10 uploads, 50 Mbit/s line | 46 / 36 MB | 49 / 22 MB | 47 / 27 MB |
| 10 uploads, 5 Mbit/s line | 2 / 35 MB | 4 / 22 MB | 3 / 25 MB |
| Router: 38 mixed connections | 383 / 42 MB / 24 broken | 265 / 26 MB | 266 / 25 MB |
| Router: 10 uploads | 243 / 33 MB | 243 / 24 MB | 242 / 24 MB |

Uploads use this package. The downloads use its memory pool, with window rules of our own on top that are not
part of it yet.

It is not better everywhere: mostly slow uploads are slower than with a fixed 256 KB, and it takes more memory
where that makes it faster.

## License

[MPL-2.0](LICENSE). Any program may use it; changes to these files must be published under the same licence.
