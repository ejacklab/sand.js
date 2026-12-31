# Before rendering

Compare unchanged clear air, D3-01 at amount 1 and three separate changes at 1. Freeze Study 01, including initial focus, seed, terrain, sun, camera and 2048 × 1152 output. All other modules deferred. Use serial software WebGL captures.

1. D3 first. A should lower absolute view transmission error against integrated density. B should reduce falsely lit samples behind blockers and absolute shaft radiance error against dense visibility. C should reduce excess direct scatter relative to a two-leg extinction calculation. Also compare all three against a common two-leg single-scatter numerical reference. Test light and heavy dust, plus zero. Inspect depth profiles for banding via adjacent residual jumps and look at actual frames for contours, edge glow and lost texture.
2. Keep at least 90% of clear rim minus hollow mean luma and 90% of clear adjacent horizontal RMS luma difference on the focused rim (grain proxy). Reject increased clipping over 0.1 percentage point above clear. These are study guardrails, not perceptual thresholds. Inspect foreground and distant shell as controls. Report mean absolute RGB differences against both controls. No default without visible benefit.
3. D1 record capture seconds, texture reads and additional storage. D2 count changed insertion sites, added shader lines and resource bindings as maintenance proxies. Break uncertain quality ties toward simpler or disabled.
4. Iterate only on an observed shortcoming. Keep failed candidates and review independently before deciding.

## Follow-up after the ridge test and first controls

The probe missed 92.7% of blocked midpoints on a deliberately narrow ridge. B removed those misses but at eight steps it left an adjacent residual jump of 0.000309 and the same fully lit error as the probe. Compare B16 to B for sampling, then BC16 (B16 plus C) to B16 and C to address that lit error. Both the probe and B at full strength missed the contrast guardrail. Compare BC16 and the original probe at 0.25 for lighter dust. Use the same controls and thresholds throughout.
