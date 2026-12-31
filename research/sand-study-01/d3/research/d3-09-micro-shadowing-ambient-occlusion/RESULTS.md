# Measurements

[Decision](README.md) · [How the tests work](METHOD.md) · [Review](VERIFY.md)

## Visibility before artistic shading

Mean absolute error on a 0–1 scale. Interior and belt use different vertices. Matched subtracts the interior mean error. Small sample repeats 256 of the interior vertices at 8192 rays. The scenes column weights the eight fixtures equally, including flat. Rotation is the maximum across scenes of the range of average signed residuals across angles. The final two columns are mean absolute errors at the center over the rotations. The constant uses each case's reference mean. HalfSamples compares the reference to a lower sample count.

| Method | Interior | Matched | Belt | Small sample | Scenes | Rotation | Slit | Wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 0.11962 | 0.07655 | 0.08696 | 0.10986 | 0.08706 | 0.10730 | 0.08306 | 0.20802 |
| probe | 0.11983 | 0.07284 | 0.08696 | 0.11259 | 0.07787 | 0.05855 | 0.07664 | 0.17002 |
| slopes | 0.18538 | 0.07952 | 0.17204 | 0.19111 | 0.13642 | 0.03500 | 0.28464 | 0.17904 |
| horizon | 0.01191 | 0.01151 | 0.01255 | 0.01280 | 0.02528 | 0.02364 | 0.08637 | 0.19578 |
| rays | 0.02452 | 0.02222 | 0.02476 | 0.02686 | 0.03314 | 0.05296 | 0.05478 | 0.17265 |
| short | 0.00687 | 0.00640 | 0.00534 | 0.00514 | 0.03342 | 0.02335 | 0.02160 | 0.04865 |
| dense | 0.00426 | 0.00423 | 0.00408 | 0.00387 | 0.00577 | 0.02234 | 0.02160 | 0.01548 |
| lattice | 0.00426 | 0.00423 | 0.00408 | 0.00387 | 0.00577 | 0.02234 | 0.02160 | 0.01548 |
| fan | 0.00174 | 0.00172 | 0.00161 | 0.00108 | 0.00173 | 0.00722 | 0.00242 | 0.00654 |
| half | 0.04594 | 0.03201 | 0.04346 | 0.04989 | 0.07564 | 0.02345 | 0.26428 | 0.12275 |
| constant | 0.06240 | 0.06240 | 0.05959 | 0.06775 | 0.07179 | 0.00000 | 0.39161 | 0.03841 |
| halfSamples | 0.00258 | 0.00258 | 0.00261 | 0.00055 | 0.00131 | 0.00255 | 0.00191 | 0.00183 |

## Original focus at 2048 × 1152

Mean and well are raw displayed luma on 0–255. RGB change is mean absolute change from the original across channels. Matched change uses a separate globally matched image. The four ratios use matched luma and are percentages of the respective original. Contrast is rim minus well. Detail is the mean of absolute horizontal and vertical first differences. Sharp contrast uses the no-blur pair. No frame gained any pixels at or below five luma units.

| Run | Mean | Well | RGB change | Matched change | Well detail | Lit detail | Contrast | Sharp contrast |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 96.606 | 27.676 | 0.000 | 0.000 | 100.000 | 100.000 | 100.000 | 100.000 |
| probe | 96.515 | 27.268 | 0.544 | 0.586 | 99.043 | 100.459 | 100.611 | 100.683 |
| low | 92.336 | 27.676 | 4.233 | 3.608 | 104.625 | 103.760 | 101.436 | 101.244 |
| high | 99.986 | 27.676 | 3.307 | 2.376 | 96.620 | 98.552 | 99.042 | 99.290 |
| openSun | 111.999 | 52.414 | 15.128 | 10.380 | 325.761 | 82.590 | 75.317 | 75.603 |
| noValley | 106.521 | 56.387 | 9.805 | 4.848 | 126.305 | 89.743 | 74.545 | 73.458 |
| noHollow | 98.020 | 35.968 | 1.401 | 2.235 | 128.953 | 98.557 | 90.612 | 90.220 |
| noSkyAO | 104.656 | 77.106 | 8.059 | 6.908 | 167.071 | 88.133 | 51.762 | 49.859 |
| noSunAO | 100.716 | 27.676 | 3.947 | 2.326 | 95.919 | 99.137 | 101.957 | 102.134 |
| noGain | 98.633 | 27.676 | 5.134 | 4.938 | 97.945 | 92.845 | 83.386 | 84.084 |
| noAO | 108.426 | 77.106 | 11.693 | 6.809 | 161.262 | 88.166 | 55.285 | 53.498 |
| slopes | 93.250 | 28.139 | 3.596 | 2.042 | 136.810 | 106.815 | 100.056 | 100.327 |
| horizon | 102.874 | 46.023 | 6.207 | 3.639 | 120.984 | 94.201 | 83.567 | 82.865 |
| rays | 102.902 | 45.819 | 6.235 | 3.599 | 122.507 | 94.602 | 83.897 | 83.222 |
| dense | 102.377 | 45.064 | 5.722 | 3.503 | 121.935 | 94.804 | 84.388 | 83.721 |
| short | 102.629 | 46.407 | 5.969 | 3.637 | 129.910 | 94.627 | 83.222 | 82.518 |
| lattice | 102.377 | 45.064 | 5.722 | 3.503 | 121.935 | 94.804 | 84.388 | 83.721 |
| half | 104.449 | 50.947 | 7.756 | 4.172 | 121.617 | 92.143 | 79.164 | 78.257 |
| separate | 104.242 | 45.064 | 7.501 | 3.835 | 119.754 | 94.446 | 84.988 | 84.415 |
| fan | 102.383 | 45.009 | 5.726 | 3.499 | 122.015 | 94.839 | 84.438 | 83.778 |
| graded | 103.685 | 37.600 | 6.974 | 3.358 | 102.873 | 94.954 | 92.207 | 91.959 |
| gradeOnly | 106.300 | 46.702 | 9.589 | 4.532 | 108.925 | 89.930 | 83.258 | 82.564 |
| noHeight | 96.313 | 27.676 | 3.040 | 3.096 | 100.304 | 97.244 | 95.328 | 95.431 |

## Work per surface and per draw

All timings in milliseconds. The first three columns are medians of three warmed Node kernel scans at 576 × 640, 1152 × 1280 and 2304 × 2560. The next three quantities describe a separate single instrumented surface generation from the seed. The forms column includes the geometry and minerals. Sun is the pair of scans in one loop. Finish includes occlusion, broad grading and packing. Surface is their total. Draw is the median of three warmed synchronized terrain draws. Lens is the median of five warmed synchronized refocus draws. Lines counts nonblank generated study lines excluding whole-line comments. A dash means no separate kernel benchmark.

| Run | ¼ grid axes | ½ axes | Full | Forms | Sun | Finish | Surface | Draw | Lens | Lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 18.9 | 117.0 | 546.6 | 725.4 | 67.4 | 674.0 | 1466.8 | 631.4 | 63.5 | 292 |
| probe | 38.8 | 215.2 | 1029.6 | 759.2 | 68.1 | 1029.0 | 1856.4 | 747.9 | 85.6 | 296 |
| low | — | — | — | 901.3 | 64.4 | 766.6 | 1732.3 | 866.6 | 91.6 | 292 |
| high | — | — | — | 840.1 | 56.7 | 740.5 | 1637.3 | 736.0 | 87.6 | 292 |
| openSun | — | — | — | 781.3 | 35.9 | 698.9 | 1516.1 | 773.0 | 93.3 | 292 |
| noValley | — | — | — | 1208.1 | 115.3 | 445.6 | 1769.1 | 721.7 | 84.8 | 282 |
| noHollow | — | — | — | 759.3 | 67.3 | 662.2 | 1488.8 | 775.6 | 127.7 | 291 |
| noSkyAO | — | — | — | 1395.7 | 131.4 | 1232.1 | 2759.3 | 929.5 | 154.6 | 292 |
| noSunAO | — | — | — | 1360.0 | 112.5 | 1236.0 | 2708.5 | 1121.8 | 136.6 | 292 |
| noGain | — | — | — | 1345.2 | 99.2 | 1164.0 | 2608.3 | 888.1 | 123.4 | 292 |
| noAO | — | — | — | 1426.7 | 120.2 | 483.9 | 2030.8 | 957.2 | 144.8 | 281 |
| slopes | 164.5 | 683.6 | 2599.2 | 1243.9 | 108.7 | 3315.7 | 4668.3 | 1103.7 | 154.9 | 330 |
| horizon | 189.4 | 753.4 | 3136.3 | 1436.0 | 119.7 | 3683.2 | 5239.0 | 795.4 | 92.1 | 330 |
| rays | 317.2 | 1293.6 | 5285.9 | 826.5 | 76.9 | 3750.4 | 4653.8 | 781.2 | 85.0 | 330 |
| dense | 461.3 | 1983.7 | 8029.7 | 1268.3 | 106.3 | 10675.9 | 12050.5 | 936.4 | 151.2 | 320 |
| short | 143.5 | 569.1 | 2260.9 | 1307.2 | 110.2 | 4693.3 | 6110.7 | 804.1 | 124.4 | 320 |
| lattice | 304.3 | 1257.3 | 4989.1 | 1195.2 | 102.4 | 5750.8 | 7048.4 | 1218.1 | 202.3 | 303 |
| half | — | — | — | 1388.4 | 112.8 | 5681.1 | 7182.4 | 1089.3 | 189.9 | 303 |
| separate | — | — | — | 1364.5 | 118.4 | 6479.9 | 7962.8 | 820.9 | 126.7 | 303 |
| fan | 1485.7 | 5937.6 | 24011.6 | 1213.6 | 133.0 | 31556.7 | 32903.3 | 873.9 | 109.7 | 320 |
| graded | — | — | — | 1023.7 | 86.2 | 4096.4 | 5206.3 | 809.3 | 97.5 | 303 |
| gradeOnly | — | — | — | 874.5 | 80.9 | 315.1 | 1270.6 | 856.1 | 108.2 | 282 |
| noHeight | — | — | — | 1185.5 | 87.3 | 1136.7 | 2409.5 | 876.3 | 131.5 | 292 |
