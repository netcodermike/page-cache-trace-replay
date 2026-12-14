# Page Cache Trace Replay

Replay synthetic page references under FIFO and LRU and compare the hits, misses, and evictions.

![Output from the bundled sample run](docs/demo.webp)

## Run

Use A C++20 compiler such as Clang, GCC, or Microsoft C++.

```sh
c++ -std=c++20 -O2 -o cache-trace main.cpp
./cache-trace sample.txt 3
```

Provide a whitespace-separated list of nonnegative page numbers and a frame count from 1 to 1024. A miss followed by a colon gives the page that was evicted. FIFO keeps a page's insertion order after a hit. LRU moves the hit page to the most recently used end. For Microsoft C++, build from a Developer Command Prompt using cl /nologo /std:c++20 /EHsc /Fe:cache-trace.exe main.cpp.

A UTF-8 byte-order mark at the start of the trace is accepted. Add `--summary` after the frame count to skip per-reference rows and show each policy’s eviction count and hit rate.

Run `python check.py` with Python 3.11 or newer to verify the sample and validation behavior.
