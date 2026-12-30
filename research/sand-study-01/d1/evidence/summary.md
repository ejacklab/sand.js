# Sand Study 01 · Computation results

12 browser launches across 3 rounds. Each launch rendered the original focus and 3 additional positions at 2048 × 1152.

Chromium 158.0.8127.0 · Three.js r188 · ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)

Baseline PNG matches to the saved Study 01 render: 3/3. All baseline captures stable across rounds: yes.

## Decision by target phase

| Trial | Target | CPU result | Median paired saving | CPU wins | Exact frames | Worst mean absolute RGB error / 255 |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| cull | First render | lower CPU · exact | +15.3% | 3/3 | 12/12 | 0.000 |
| scale | First render | inconclusive · changed | -2.6% | 1/3 | 0/12 | 2.028 |
| samples | Refocus | lower CPU · changed | +48.9% | 3/3 | 0/12 | 1.872 |

Lower CPU requires at least three rounds, a gain in every paired round and a median saving of at least 5%. This is a screening rule. Exact means all RGBA pixels match. A difference does not establish whether people can see it.

## First render

| Trial | Median CPU s | Paired CPU saving by round | Median elapsed s | Paired elapsed saving | Median peak RSS MiB |
| --- | ---: | --- | ---: | ---: | ---: |
| baseline | 181.45 | — | 39.32 | — | 644.4 |
| cull | 150.83 | +12.9%, +15.3%, +20.0% | 34.80 | +11.5% | 645.6 |
| scale | 187.09 | -2.6%, -5.1%, +7.1% | 39.36 | -0.1% | 614.5 |
| samples | 203.88 | -17.5%, -14.5%, +7.2% | 46.55 | -18.4% | 645.4 |

## Refocus

| Trial | Median CPU s | Paired CPU saving by round | Median elapsed s | Paired elapsed saving | Median peak RSS MiB |
| --- | ---: | --- | ---: | ---: | ---: |
| baseline | 16.94 | — | 2.58 | — | 550.2 |
| cull | 14.67 | -37.7%, -3.7%, +13.4% | 2.11 | -0.9% | 552.9 |
| scale | 13.85 | -25.4%, +1.3%, +18.2% | 2.05 | -0.5% | 524.4 |
| samples | 8.56 | +48.9%, +36.0%, +59.0% | 1.25 | +49.9% | 551.0 |

## First render plus all focus changes

| Trial | Median CPU s | Paired CPU saving by round | Median elapsed s | Paired elapsed saving | Median peak RSS MiB |
| --- | ---: | --- | ---: | ---: | ---: |
| baseline | 231.15 | — | 46.51 | — | 644.4 |
| cull | 193.08 | +3.8%, +11.9%, +18.5% | 41.30 | +9.4% | 645.6 |
| scale | 227.49 | -7.3%, -3.8%, +8.4% | 45.46 | +0.2% | 614.5 |
| samples | 229.95 | -5.7%, -4.9%, +17.5% | 50.37 | -10.5% | 645.4 |

## Work per view

| Trial | Change | Submitted tiles | Terrain triangles | Internal pixels¹ | Focus texture lookups¹ |
| --- | --- | ---: | ---: | ---: | ---: |
| baseline | Original | 360 | 11,796,480 | 5,164,824 | 125,042,688 |
| cull | Skip invisible tiles | 242 | 7,929,856 | 5,164,824 | 125,042,688 |
| scale | Internal scale · 1.0 | 360 | 11,796,480 | 2,359,296 | 125,042,688 |
| samples | Blur taps · 26 | 360 | 11,796,480 | 5,164,824 | 63,700,992 |

¹ Calculated from scale, output dimensions and shader taps. Assumes the target fits the texture limit. Includes one depth lookup per pixel. These are nominal workloads, not hardware counters.

Savings are 100 × (baseline − trial) / baseline, paired within each round. Positive values mean less work or time. Absolute medians are reported separately. Refocus uses the median across positions within each launch. The combined workload sums timed phases and takes the largest measured RSS. It excludes PNG capture and pauses. CPU seconds sum across processes and cores. RSS includes shared memory and is approximate. Software rendering cannot establish device GPU time or energy savings.

[Trial table](trials.csv) · [Full results and settings](results.json)
