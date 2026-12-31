"""Evaluate the actual glint snippets on a hemisphere in floating-point GLES."""
import ctypes as c
import json
import math
from pathlib import Path
import sys

import numpy as np

from checks import save
from models import MODELS, ORIGINAL, apply, shader
from replay import COLOR, FLOAT, FRAME, POINTER, RGBA, TEXTURE, check, object_id, program, start

VIEWS = [1., .5, .2, .05]
VERTEX = """
void main() {
    vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(p*2.-1., 0., 1.);
}
"""
SAMPLE = """
uniform vec2 grid;
uniform float viewZ;
float response(vec3 L, vec3 V) {
    vec3 N = vec3(0.,0.,1.), H = normalize(L+V);
    vec4 mat = vec4(1.);
    float sunVis = 1., light = max(dot(N,L),0.);
    BODY
    return glint;
}
void main() {
    float phi = gl_FragCoord.x*6.28318530718/grid.x;
    float z = gl_FragCoord.y/grid.y;
    vec3 L = vec3(normalize(vec2(cos(phi),sin(phi)))*sqrt(1.-z*z), z);
    vec3 V = vec3(sqrt(1.-viewZ*viewZ),0.,viewZ);
    vec3 back = normalize(vec3(-1.,0.,-0.1));
    vec3 front = normalize(vec3(1.,0.,0.3));
    gl_FragColor = vec4(response(L,V), response(V,L),
                        response(back,front), response(front,back));
}
"""


def grid(gl, width, height):
    gl.glBindFramebuffer(FRAME, object_id(gl.glGenFramebuffers))
    texture = object_id(gl.glGenTextures)
    gl.glBindTexture(TEXTURE, texture)
    gl.glTexStorage2D(TEXTURE, 1, 0x8814, width, height)  # RGBA32F
    gl.glFramebufferTexture2D(FRAME, COLOR, TEXTURE, texture, 0)
    if gl.glCheckFramebufferStatus(FRAME) != 0x8CD5:
        raise RuntimeError("Need floating-point render targets")
    gl.glViewport(0, 0, width, height)
    return np.empty((height, width, 4), dtype=np.float32)


def read(gl, values):
    gl.glDrawArrays(4, 0, 3)
    gl.glReadPixels(0, 0, values.shape[1], values.shape[0], RGBA, 0x1406, POINTER(values.ctypes.data))
    check(gl)
    if not np.isfinite(values).all() or values.min() < 0:
        raise ValueError("Negative or non-finite specular response")


def evaluate(gl, name, values):
    helpers, body = shader(name) if name in MODELS else ("", apply(ORIGINAL, name))
    pid = program(gl, VERTEX, helpers + SAMPLE.replace("BODY", body))
    gl.glUseProgram(pid)
    h, w = values.shape[:2]
    gl.glUniform2f(gl.glGetUniformLocation(pid, b"grid"), FLOAT(w), FLOAT(h))
    cos_l = (np.arange(h)[:, None]+.5)/h
    energy = []
    residual = 0.
    for cos_v in VIEWS:
        gl.glUniform1f(gl.glGetUniformLocation(pid, b"viewZ"), FLOAT(cos_v))
        read(gl, values)
        # The shader already includes the incident cosine. Midpoints in dφ d(cosθ).
        energy.append(round(float(values[:, :, 0].mean(dtype=np.float64)*2*math.pi), 7))
        forward = values[:, :, 0] / cos_l
        reverse = values[:, :, 1].astype(float) / cos_v
        relative = np.abs(forward-reverse) / np.maximum(1., np.maximum(forward, reverse))
        residual = max(residual, float(relative.max()))
    result = dict(integral=energy, max_reciprocity_error=float(f"{residual:.6g}"),
                  back_light=float(values[0, 0, 2]), back_view=float(values[0, 0, 3]))
    gl.glDeleteProgram(pid)
    return result


def run():
    gl = start()
    gl.glDisable(0x0BD0)
    names = ["baseline", "probe50", "probe100", *MODELS]
    small = grid(gl, 1024, 256)
    coarse = {n: evaluate(gl, n, small) for n in names}
    large = grid(gl, 2048, 512)
    rows = {}
    for name in names:
        result = evaluate(gl, name, large)
        diff = np.subtract(result["integral"], coarse[name]["integral"])
        result["max_grid_delta"] = round(float(np.abs(diff).max()), 7)
        rows[name] = result
        print(name, result, flush=True)
        if name in MODELS and (max(result["integral"]) > 1.005 or min(result["integral"]) <= 0
                               or result["max_grid_delta"] > .005
                               or result["max_reciprocity_error"] > .001
                               or result["back_light"] or result["back_view"]):
            raise ValueError(f"Angular test failed for {name}")
    # For N=V, the original is 5.8 * ((1+cos(theta_L))/2)^58.
    expected = 4*math.pi*5.8*(1-2**-59)/59
    if abs(rows["baseline"]["integral"][0] - expected) > .001:
        raise ValueError("Analytic cosine-power control failed")
    # Test Fresnel independently of D and masking, including the air/quartz limits.
    helpers, _ = shader("ggx")
    pid = program(gl, VERTEX, helpers + """
        void main() {
            gl_FragColor=vec4(quartzF(1.),quartzF(0.),quartzF(.471958),quartzF(.5));
        }""")
    gl.glUseProgram(pid)
    read(gl, large)
    fresnel = large[0, 0].tolist()
    np.testing.assert_allclose(fresnel, [.04575776, 1., .10640286, .09641792], atol=1e-6)
    return dict(cos_view=VIEWS, fresnel=fresnel, results=rows)


if __name__ == "__main__":
    save(Path(sys.argv[1]), (json.dumps(run(), indent=2)+"\n").encode())
