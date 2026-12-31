"""The AI sees this menu. No technology code is imported while planning."""
CATALOG = {
    "D3-01": ("d3_01_volumetric", "Volumetric lighting", "Is dust visible in grazing light? Check shafts and haze."),
    "D3-02": ("d3_02_pbr", "Physically based rendering (PBR)", "Does a GGX specular lobe make grains look less plastic?"),
    "D3-03": ("d3_03_planar_reflection", "Planar reflection", "Wet scene only. Adds a still pool. Check bank alignment and reflection."),
    "D3-04": ("d3_04_atmosphere", "Atmospheric perspective", "Does distance need contrast loss? Keep the near field clear."),
    "D3-05": ("d3_05_dof", "Depth of field", "Does background blur leak across the rim or into grains in focus?"),
    "D3-06": ("d3_06_grain_geometry", "Granular geometry and distribution", "Do faceted grain caps look more natural than domes?"),
    "D3-07": ("d3_07_granular_scattering", "Granular light scattering", "Does local warm spill help translucent grains without bleeding through ridges?"),
    "D3-08": ("d3_08_glints", "Microfacet glints and sparkles", "Can isolated highlight spikes be softened while keeping sparkle?"),
    "D3-09": ("d3_09_occlusion", "Micro-shadowing and ambient occlusion", "Do diagonal samples improve contact depth and reduce directional bias?"),
    "D3-10": ("d3_10_hdr", "HDR and tone mapping", "Do bright grains retain color and detail after defocus? Requires float targets."),
    "D3-11": ("d3_11_skylight", "Directional skylight and environment lighting", "Can we see texture in dark regions without flattening the hollow?"),
    "D3-12": ("d3_12_soft_shadows", "Contact-hardening soft shadows", "Are penumbras more continuous, with convincing contact edges?")
}
