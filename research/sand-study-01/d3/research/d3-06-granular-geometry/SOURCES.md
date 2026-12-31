# What real grains can tell us

**The strongest photographic cue for this study is variation within a size class.** On the same bed, neighboring grains can show a flat face, a worn corner and a smoothly rounded flank. A uniform cut on every crown risks replacing one repeated shape with another. There is much less evidence for a particular spacing or sorting strength.

## Beach sand under magnification

I inspected four photographs in [DigitalGrainSize/pyDGS](https://github.com/DigitalGrainSize/pyDGS/tree/0987382a5237218379d1878d2b54eaaaac85ca87/data). The links below open the originals. To repeat the inspection, crop each 2592 × 1944 image to x 1046–1546 and y 772–1172, measured from the upper left with the end excluded. View the crops at native pixels.

| Photograph | Sieve interval (µm) | P16 / P50 / P84 (image pixels) | Center crop observations |
| --- | ---: | ---: | --- |
| [0202](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0202.JPG) | 1000–1400 | 73.00 / 84.43 / 98.00 | A long narrow central grain and a broader pale grain with straight edges. Dark interstices obscure contacts. |
| [0229](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0229.JPG) | 180–250 | 19.04 / 21.89 / 25.05 | Blocky and rounded outlines touch. Smaller exposed slivers sit between larger faces. |
| [0249](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0249.JPG) | 90–125 | 8.21 / 9.98 / 12.26 | Packed irregular outlines remain visible. Individual face slopes are difficult to judge. |
| [0254](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0254.JPG) | 63–90 | 6.57 / 8.65 / 10.43 | Pale edges and dark inclusions read as texture. Few faces can be traced with confidence. |

Values are the corresponding filename rows in the [SediNet Pescadero table](https://github.com/DigitalGrainSize/SediNet/blob/666ffaa5edc9b83d860aecaab309b12fc55600e9/grain_size_sieved_sands/data_pescadero.csv), rounded to two decimals. These are whole-image labels, independent of the crops. In [Buscombe, SediNet](https://doi.org/10.1002/esp.4760) ([paper inspected](https://github.com/DigitalGrainSize/SediNet/blob/666ffaa5edc9b83d860aecaab309b12fc55600e9/docs/Buscombe-2019-Earth_Surface_Processes_and_Landforms.pdf)), the grain-size methods describe manual measurement of apparent intermediate axes. Figure 6 credits David Rubin for the Pescadero, California beach samples. The paper reports 31 images in that experiment. The linked CSV has 35 data rows. The four filename matches do not reconstruct the train/test split.

A sieve aperture, a visible axis, a stamp diameter and the width of a surviving patch measure different things. These photographs show separate sieved fractions. Pooling them would impose an arbitrary mixture and erase the original spatial relationships. Study 01 has no calibrated millimeters per cell or matching optical setup. None of the table values serves as a target pixel width, color, packing fraction or error threshold.

For a wider range, I also inspected [Buscombe (2013), Fig. 4, p. 1718](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/ref/Buscombe_2013_sedimentology_10.1111-sed.12049.pdf) ([DOI](https://doi.org/10.1111/sed.12049)). Panel A shows dense fine texture and scattered dark grains. Panel F shows pronounced coarse clusters amid much finer material. The set spans beaches, rivers and shelves and includes gravel. F is a useful counterexample to universal uniform spacing. It does not establish a clump scale for this beach. The paper's wavelet analysis also explains why broad image spectra can carry grain-size information. Lighting, depth of field and subpixel grains confound that inference here.

## Three hypotheses, three different failure modes

### Shape · vary the cuts

Sediment source, fracture and abrasion can produce different combinations of form, corner roundness and surface roughness. A long grain can have rounded ends. A nearly equant grain can have sharp corners. The classic [Wentworth scale](https://doi.org/10.1086/622910) places sand between 1/16 and 2 mm, across several size classes. Size alone identifies neither mineral nor weathering history. For separate visual classes see SediNet Figure 2 and [Powers (1953), A new roundness scale for sedimentary particles](https://doi.org/10.1306/D4269567-2B26-11D7-8648000102C1865D).

The [study generator](../../../study.js#L82-L117) makes an elongated ellipse, then adds a convex crown and random height variation. The [probe](../../modules/d3_06_grain_geometry.py) uses one set of clipping planes in local coordinates, including on shell chips. [Shape](variants.py) rotates three planes relative to each ellipse and varies their offsets, leaving shells alone. This changes the population of exposed slopes and therefore highlights and small shadows. It cannot make a broken footprint, undercut or concavity. Axis ratios describe the stamp's form. A spherical surface-area ratio would require a closed grain, and even a 2D corner-curvature measurement needs a resolved outline. A change in normalized crown diversity alone establishes neither.

### Sort · correlate sizes without changing the stock of grains

In a shearing mixture, smaller grains can fall into voids more readily, creating vertical segregation. See [Gray and Thornton (2005), A theory for particle size segregation in shallow granular free-surface flows](https://doi.org/10.1098/rspa.2004.1420). Lateral exposure also depends on transport and deposition history. The original radius law emphasizes small stamps through a fourth-power draw and adds a rare coarse tail. Changing its histogram would confound size and arrangement.

Sort instead pairs successive marks and gives the larger footprint the higher of two smooth field values when both sites are interior. Integer displacement preserves the fractional phase of each mark. The field uses 96-cell spacing by design, without a measured geological wavelength. Check the local correlation of footprint sizes and variation across windows separately from the global histogram. A preserved histogram still allows coarse grains to hide small neighbors. Large artificial patches or field-aligned streaks count against this method. No flow direction, material segregation or conserved mass follows from exchanging locations.

### Space · discourage near-coincident centers

Three-dimensional grains exclude volume. Two projected silhouettes may overlap when grains sit at different heights. Enforcing disjoint ellipses would mistakenly rule out this common view. In the [Buscombe and Rubin simulation toolbox](https://github.com/DigitalGrainSize/SandSimulationToolbox/tree/fdcce7dd852bc7b5857a2404f5e56c29445b275a), the [original implementation](https://github.com/DigitalGrainSize/SandSimulationToolbox/blob/fdcce7dd852bc7b5857a2404f5e56c29445b275a/simgrains.m#L540-L568) builds 3D Voronoi regions from centers and adjusts concentration. This gives richer geometry at the cost of a different representation.

Space borrows the idea of choosing among candidates from [Mitchell (1991), Spectrally optimal sampling for distribution ray tracing](https://doi.org/10.1145/122718.122736). It scores the existing site and three local alternatives with a smooth two-cell crowding kernel and a displacement penalty. The radius is fixed regardless of grain size. This favors small moves away from crowded locations, with no hard exclusion or equilibrium. Check normalized nearest distances and remaining exposed fragments together. Fewer close centers can still leave a conspicuously uniform pattern or buried small grains. A single-valued heightfield cannot measure subsurface void ratio or contact forces.

## Scale and filtering

Near the camera a resolved broken edge may require an explicit mesh. At intermediate scale a refined heightfield retains some silhouette and local shadow information at roughly four times the samples for each doubling of linear resolution. Farther away, filter over the projected pixel footprint. At low pitch it is elongated, so a circular blur can erase detail along one axis before removing aliasing along the other. For a working example see [pbrt-v4's elliptical weighted average filter](https://github.com/mmp/pbrt-v4/blob/b606ad9939ba076952c99e3a1a3e0a5d10f37fd9/src/pbrt/util/mipmap.cpp#L264-L283), which limits anisotropy and blends adjacent levels. That code filters texture values. Averaging heights before lighting can discard shadowing and normal variation, so check filtered appearance against a supersampled shaded reference. [The representation test](LOD.md) addresses geometric error separately. Motion stability would require a camera path.

The DOI-only links above provide historical background. The inspected evidence comes from the pinned photographs, data, author-hosted papers and code. No external imagery is bundled.
