# Independent review of D3-10

**Keep the linear half-float path where the renderer can demonstrate it.** For this fixed sunset, test the original probe at strength 0.75. The full shoulder is safer for the brighter exposure. Keep the complete byte path as fallback. A successful draw and zero white pixels are insufficient to verify HDR storage.

## Where the information goes

I checked the storage and curve SRR evidence against the [protocol](PROTOCOL.md). I read the individual 3031 × 1704 terrain and 2048 × 1152 lens arrays and recomputed the sum of absolute RGB errors divided by total reference RGB using double-precision reductions. The GLES float32 draw is the numerical control.

- **Range and precision PASS for linear half.** Terrain peaks at 13.945806, with 43,630 sites above the original 1/0.45 ceiling in at least one channel. Linear half gives 0.03522% error before filtering and 0.04627% after. Its worst absolute channel errors are 0.00781 and 0.02549 respectively. This is a bound on observed errors for this frame.
- **Linear filtering PASS. Extra range alone FAIL.** The decoded square-root float32 terrain has only 0.0000047% relative error. After filtering that rises to 2.763%, even though depth is also float32. Squaring a weighted average of square roots loses the weighted variance of the roots. This especially affects a bright grain against darker neighbors. The wider byte version still has 2.786% lens error, compared with 3.994% for original bytes. No final exposure adjustment restores an erased point highlight.

## Display and native crops

I recomputed display means, region contrast, horizontal differences and endpoint counts from full-size PNGs. I reviewed the [matched crops](evidence/matched.webp) at native scale, including the blurred foreground, and compared the bright bank at x 55–213, y 91–223 at 0 and +2 EV. The byte control has mean luma 96.58, hollow 33.55, rim minus hollow 83.44 and mean red minus blue 49.24.

- **Original curve on linear half PASS at 0 EV with a warning.** Its 2,051 endpoint pixels are below the 0.1 percentage point flag. At +2 EV, 248,142 hit 255 in at least one channel. The bright bank loses separation.
- **Full probe PASS on native linear half.** At 0 EV the hollow stays at 33.53, rim contrast falls to 80.56 and focused horizontal RMS falls from 12.20 to 11.29. Red minus blue falls to 45.13. The bank looks less warm, but individual bright grains remain distinct under stress. There are zero endpoint pixels at both exposures. At matched brightness the hollow reaches 34.21 and the warmth measure recovers only to 45.55.
- **Extended Reinhard FAIL.** The matched hollow stays close at 33.84 but 6,982 pixels hit the upper rail. The warm bank becomes conspicuously orange. **Knee PASS for rail suppression, FAIL for appearance.** Matched red minus blue reaches 55.97. At +2 EV the bank becomes a broad orange patch even with zero rails. Defocused foreground RMS falls to 3.21 against 3.66 for the full probe at that exposure. Preserving linear RGB ratios does not guarantee the intended display appearance.
- **ACES fit and AgX FAIL for hollow retention.** Matched global means are within 0.2 levels of the byte control. Hollow means are only 16.95 and 22.42. The ACES fit emphasizes edges while burying dim grains. AgX makes the illuminated bank paler. Mean matching rules out a simple overall brightness explanation.

**Intermediate strength check.** I applied the shipped coefficient mix at 0.75 independently in float64 to the saved linear half lens values, then applied the study display power, saved dither and nearest byte rounding. At 0 EV this predicts mean 95.67, rim 115.25, red minus blue 46.35 and zero endpoint pixels. At +2 EV I count 2,477 endpoint pixels (0.105%), just above the screen against the original byte control. This calculation supports a fixed-scene compromise. It does not verify a browser implementation.

## Browser control and remaining gaps

**Shipped browser probe FAIL as an HDR control.** The published standalone page does not export `THREE.HalfFloatType`. The lead measured an eight-bit red attachment. Independently, I found browser output maxima of (187,187,185) versus (239,225,209) for the native full probe. A unit input ceiling followed by c/(1+c), display power and dither predicts about 187. Browser and native maximum absolute differences alone are noisy, but this systematic ceiling matters. The first browser knee run also peaks at only 219 red versus 251 native. **Forced fallback PASS** for reproducing the original browser image byte for byte. Require a verified float attachment and above-one signal before relying on a corrected path.

**BLOCKED for absolute color realism and device-wide support.** The sunset intent and paired controls provide an appearance target. The shader does not supply calibrated mineral spectra, and the review has no matched physical photograph or mobile GPU result. These SDR frames cannot establish HDR display behavior or adaptation during motion.

## Corrected WebGL follow-up

**PASS for the corrected Chromium path.** I checked the four validated PNG digests against the capability record and compared the bright bank at native scale. The [readback](evidence/reading.json) confirms the 3031 × 1704 attachment changed from 8 to 16 red bits and the terrain peak rose from 1 to 13.9375 without a GL error. The corrected full probe now peaks at (239,225,209), matching native GLES. The corrected knee still turns the bank orange. Forced fallback keeps the original browser digest.

**PASS for 0.75 at the study exposure.** My recomputation from the actual native frame gives mean 95.674, rim 115.250 and red minus blue 46.345. Corrected WebGL gives 95.682, 115.276 and 46.344, with a whole-frame RGB mean absolute difference of 0.162 codes against native. Neither frame hits 255. The bright bank retains more warmth than the full probe. The native +2 EV frame confirms the predicted 2,477 endpoint pixels. I recommend 0.75 at 0 EV for this scene and the full shoulder under the brighter stress condition.
