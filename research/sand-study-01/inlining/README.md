# Does removing three calls make Sand.js faster?

**Keep the shared hollow formula for now.** V8 already inlined three helpers in the original Study 01 calculation. Expanding the code by hand removed 1,743,600 JavaScript helper calls per terrain build, but the two timing runs disagreed. Fresh agents also saw no consistent improvement when editing the expanded code.

## What V8 did

The [original study](https://github.com/ejacklab/sand.js/blob/65e20706580af5fb3c980a95c43c83a45a10e72c/research/sand-study-01/study.js#L25-L46) samples the main depression along the path `makeSurface → land → hollow → noise`. The last step runs only on points that pass two spatial tests. The source is easy to trace. Counting the calls that remain in optimized machine code is a different measurement.

Inlining lets the compiler place a function's work inside its caller. The [V8 team describes how runtime feedback guides those decisions](https://v8.dev/blog/javascript-code-coverage#behind-the-scenes). In a separate Chromium diagnostic run, the [filtered trace](evidence/trace.txt) showed these decisions for the original grid.

| Caller | Functions V8 inlined into it |
| --- | --- |
| `hollow` | `noise`, `clamp`, `square` |
| `land` | `hill`, `square` |
| `hill` | `square` |

A second capture reproduced all six distinct decisions. This shows that the compiler already performed some of the work we tried manually. The trace cannot tell us which calls survived in every timed iteration or how much time inlining saved. We did not disable compiler inlining for a controlled comparison.

## D1 · Computation

The [manual change](evidence/three.diff) moved the main hollow into `land`, moved `land` into the grid loop, then expanded the main hollow's noise, clamp and square calculations. The other three hollows still use the shared function. This is why `hollow` still appears in the final trace.

[Source counters](evidence/counts.json) recorded 58,142,210 calls across seven helpers in the original grid and 56,398,610 after the change. The 3.00% reduction consists of 657,495 calls each to the selected hollow and to `land`, plus five helper calls at each of 85,722 qualifying points. The arithmetic remained. The JavaScript grew by 1,640 bytes before compression.

| Three layers removed vs original | Median paired change in grid time | Faster rounds |
| --- | ---: | ---: |
| [Six designs, balanced order](evidence/timings.json) | 2.90% slower | 12/24 |
| [Fresh process, alternating the two designs](evidence/repeat.json) | 4.46% faster | 15/24 |

Chromium 158.0.8127.0 on Linux x64 ran six warm-ups per design and 24 measured rounds. We took the median of `100 × (candidate time / original time − 1)` across rounds. The timer covered the first terrain grid loop. Counters, tracing, output checks, grain placement, lighting and WebGL drawing stayed outside the timer. These measurements tell us little about a cold start or phone performance.

The six designs were the original, an extra forwarding function, a dedicated function with its own formula, and the three successive removals. The forwarding version added a layer. Its [earlier 4.32% slowdown](evidence/wrapper-pilot.json) did not repeat in the six-design comparison, where it was 0.95% faster by paired median and won 12/24 rounds. We cannot attribute the earlier result to the extra call.

## D2 · Can a fresh agent build faster?

Fifteen fresh agents each received one task and one submission. The clock ran from task reveal through inspection, editing, syntax checking and packaging a standalone HTML page. The agents edited existing JavaScript. We excluded provisioning, independent validation and rendering. All 15 first submissions matched the expected terrain at all 657,495 positions.

| Task | Original | Three layers removed |
| --- | ---: | ---: |
| Move and deepen the main hollow | 7.05 s | 6.66 s |
| Add a half-size hollow | 7.36 s | 6.67 s |
| Change bank roughness for all four hollows | 8.52 s | 10.16 s |
| **Mean time per accepted build** | **7.64 s** | **7.83 s** |

Each task cell averages two independent assignments. Three additional agents tested named settings with the original call structure, once per task. The [task descriptions and individual results](evidence/agent-builds.json) include those controls. The expanded code was quicker in two of six matched assignments. Across tasks it took 6.27% less time in round one and 10.87% more in the repeat.

The shared bank edit exposed a concrete maintenance cost. The original needed one expression changed. The expanded version needed the same correction in two places. Both agents found both places. The small sample, tool latency and simultaneous changes to naming, layout and duplication leave the effect of call depth alone unresolved.

## D3 · Visual quality

All six designs produced identical heights before Float32 rounding. The browser also compared the Float32 grids bit for bit after each round. The dedicated function and the three successive removals each matched the original PNG at initial focus and three refocus positions. All [16 comparisons](evidence/frames.json) matched at 2048 × 1152 in Chromium with SwiftShader. This checks fidelity to the study under those settings. It does not measure realism.

## Reproduce the compiler observation

Run [trace.py](trace.py) from the repository root with Python 3.12 and Playwright. The script checks the study source, extracts its first grid loop, executes it four times with V8 tracing enabled, removes addresses and prints distinct matching decisions. It writes no benchmarks. Set `CHROMIUM` to a matching executable for the closest comparison. Other builds may choose different inlining strategies.

```sh
python -m pip install playwright
python -m playwright install chromium
python research/sand-study-01/inlining/trace.py
```

## What to try next

For computation, measure how much sand work can be skipped before changing call depth. For agent usability, compare a clear sand operation with the current API while holding the underlying calculation fixed. For both tests, check the generated terrain and image before crediting a speedup.
