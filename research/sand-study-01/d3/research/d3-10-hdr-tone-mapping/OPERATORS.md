# Display curves at a common exposure

[operators.py](operators.py) provides `glsl(name)` for a single GLSL ES function and `tone(name, c)` for a NumPy float64 evaluation. Each accepts nonnegative scene-linear RGB with sRGB primaries **after** focus accumulation and exposure. The result is display-linear RGB for the study's SDR output. Apply the study's power 1/2.2, dithering and final output conversion once, outside the operator. This preserves the existing display approximation, including its difference from the piecewise sRGB transfer function.

Exposure is a common scalar on input RGB. For a fixed-exposure run set it to one for every curve. A brightness match requires a separate comparison because each curve places middle gray differently. None adapts to the frame or samples neighboring pixels. Switching curves requires no new textures, history or render passes. An upstream storage clip cannot be inverted by any of them.

## Controls

- **original** evaluates the [study](../../../study.js) curve c / (1 + k c) independently with k = (0.60, 0.72, 0.73). An equal RGB input produces a warmer result. Values above one remain available to measure before final output clipping. Red reaches one first, at input 2.5.
- **probe** evaluates the [shipped D3-10 curve](../../modules/d3_10_hdr.py) at strength one, c / (1 + c). This is channel-wise simple Reinhard. Every positive input stays below one in exact arithmetic, while the strongest channels compress most. The module separately changes storage and filtering, which these functions leave to the caller.

## Candidates

**reinhard · global luminance curve.** [Reinhard et al., Photographic Tone Reproduction for Digital Images (2002), equation 4](https://www.cs.utah.edu/docs/techreports/2002/pdf/UUCS-02-001.pdf) gives the extended operator. Treat the exposed input as already scaled. Compute Y with linear RGB weights (0.2126, 0.7152, 0.0722). The chosen white is 4, two stops above a unit input. Multiply all channels by (1 + Y / 16) / (1 + Y), then clamp RGB to [0,1]. Cancelling Y analytically avoids division by zero. Ratios survive until one channel hits the gamut boundary. A red glint can clip well before luminance reaches white. This experiment omits automatic key selection and local adaptation.

**aces · fitted filmic response.** Use the [Three.js ACESFilmic implementation](../../../../../src/renderers/shaders/ShaderChunk/tonemapping_pars_fragment.glsl.js), derived from [Stephen Hill's fit](https://github.com/selfshadow/ltc_code/blob/master/webgl/shaders/ltc/ltc_blit.fs). The input matrix mixes channels, a rational fit approximates the rendering and output transforms, and the output matrix returns to linear sRGB before clamping. Omit Three.js's subjective 1/0.6 exposure boost to compare the same radiance. An equivalent call to Three.js's built-in ACESFilmic would use 0.6 times this experiment's exposure. The negative constant in the fitted numerator can map dim values below zero before clipping, a risk in hollows. This fit does not implement a full ACES color pipeline.

**agx · log-domain filmic response.** Follow the same Three.js shader's adaptation of [Filament's AgX](https://github.com/google/filament/pull/7236) with the [polynomial contrast approximation](https://iolite-engine.com/blog_posts/minimal_agx_implementation). Convert to Rec. 2020 primaries, apply the inset matrix and normalize log₂ values over [−12.47393, 4.026069]. Clamp, evaluate the sixth-degree sigmoid approximation, apply the outset matrix and raise nonnegative values to 2.2 to return to linear values. Convert back to linear sRGB and clamp. The internal power linearizes the model's response. The common display encoding still follows. No optional creative look is active. Cross-channel mixing can soften highlight color differences. Above the log window the response saturates even when the final value falls just below one, so exact-white counts alone can miss detail loss.

## Reproduction checks

At neutral input 0.18, before display encoding, the float64 results are as follows.

| Curve | R | G | B |
| --- | ---: | ---: | ---: |
| original | 0.162455 | 0.159348 | 0.159095 |
| probe | 0.152542 | 0.152542 | 0.152542 |
| reinhard | 0.154258 | 0.154258 | 0.154258 |
| aces | 0.105591 | 0.105591 | 0.105590 |
| agx | 0.214549 | 0.214502 | 0.214499 |

Use a colored input as well. Unit red through AgX should give approximately (0.723276, 0.105847, 0.066736). The small channel differences on neutral colors reflect rounded conversion coefficients. Matrix constants are shared between the two implementations, so matching numerical outputs alone cannot detect an incorrect coefficient. Compare against the linked shader for that check. GLSL evaluates the AgX polynomial as powers and NumPy uses Horner evaluation. Finite precision produces larger discrepancies here than in the rational curves.

## Follow-up · knee

Keep the extended luminance calculation before the channel clamp. With peak p of the resulting channels, pass through p ≤ .75. Otherwise map the peak to .75 + .25(p − .75)/(.25 + p − .75) and scale all channels by the mapped peak divided by p. Value and first derivative agree at the join. The tail approaches one with falling slope. This is a study-specific gamut constraint, not a standardized view transform. It retains channel ratios before display encoding, at the cost of departing from the original luminance target. High values of red can now reduce the other two channels. Check warm bias and compressed highlights before adopting it.

## Existing strength as a simpler alternative

For the partial trial keep the probe at .75. Its channel coefficients are (.90,.93,.9325). At a scene value x the first channel crosses one when x = 1/(1−.90) = 10. At full strength no finite value crosses one before the display power and noise. The recommendation uses the *same half-float target and linear lens* in both cases. Switching to the original byte target instead would also require the original encoder, decoder and exposure scale.
