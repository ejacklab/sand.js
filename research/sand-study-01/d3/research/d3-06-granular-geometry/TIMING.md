# Cold surface generation

Run from this directory with the D3 Python environment and Node on PATH. Shut down concurrent benchmarks first. Save standard output in a fresh file. The command shown regenerates all published treatments.

```sh
python -B timing.py mixed partial combined > evidence/timing.json
```

The default treatments are original, probe, shape, sort, space and indexed. The recorded run appended Mixed, Partial and Combined. Append refinement names from [variants.py](variants.py) after `timing.py` to measure them in the same rotation. The driver runs one fresh Node process per observation. It calls the pinned generator once per process at seed 83704216. No rerender, diagnostic ownership grid, browser or GPU is involved.

## D1 · What the numbers measure

Five full-count rounds rotate the starting treatment by one place per round. The summary reports medians and nearest-rank p95 values. With five measurements p95 is the maximum. Keep the individual rows to inspect variability and paired differences. The last two rounds use 516,096 and 1,548,288 mineral marks, respectively, versus 1,032,192 in the main run. These single observations test sensitivity to stamp count at a fixed 2304 × 2560 grid. All include ten shell chips. Increased count consumes more random draws before the chips. Use comparisons within a count for matched jitter.

- **stamp_ms** starts after bed and initial tint setup. It includes any extra placement grid, mark generation, placement, height and color updates, and shell stamping. It stops before horizon calculation.
- **total_ms** spans the cold call to `makeSurface()`, including stamping, bed, shadows and occlusion. Node startup, initial global noise table creation, output hashing and serialization lie outside this interval. Both timers use elapsed time and remain sensitive to host contention and V8 compilation.
- **peak_rss_kib** reads Node's process high-water mark immediately after generation, including runtime memory since launch. This is process memory on the recorded platform. GPU memory and subsequent hashing are outside this observation.
- **typed_bytes** sums the allocated backing stores of the noise table, top, tint, copied bed, coarse base and two horizon rows. The sum is 73,689,436 bytes. Space adds one 23,592,960-byte crowd grid. This static allocation budget excludes JS objects and makes no assumption about overlapping lifetimes. Update the inventory if a refinement introduces another buffer.

Each row includes the final RNG and separate SHA-256 digests of the raw native-endian Float32 height bytes and Uint8 RGBA tint bytes after all lighting updates. The driver rejects divergent final RNG states at matched counts and inconsistent repeat outputs for a given treatment. Compare the full-count digests against the independent instrumented outputs to catch measurement-induced differences.

## D2 · Integration work

The driver counts lines added and removed by Python `difflib.ndiff` on the generated JavaScript versus the original, including comments, before instrumentation. The source digest identifies that generated version. All treatments keep the same renderer bindings and passes. Counts describe edit size. They cannot predict an agent's completion rate.

| Treatment | Added / removed | State and maintenance risk |
| --- | ---: | --- |
| Original | 0 / 0 | Existing generator |
| Probe | 6 / 1 | Local cap math also cuts chips |
| Shape | 13 / 1 | Chip flag and per-mark cut parameters depend on the RNG state at stamp entry |
| Sort | 33 / 1 | One pending mark and RNG replay per pair. The dry footprint walk must match the stamp loop. Counts must be even |
| Space | 30 / 1 | One extra grid, bilinear reads, kernel writes and bounded integer alternatives. Interior checks protect texture edges |
| Mixed | 17 / 1 | Second hash and size threshold for optional cuts |
| Partial | 33 / 1 | Reuses the angle state, biasing pair selection |
| Indexed | 34 / 1 | One extra counter replaces the angle selection |
| Combined | 47 / 2 | Mixed stamp plus Space grid and search |
