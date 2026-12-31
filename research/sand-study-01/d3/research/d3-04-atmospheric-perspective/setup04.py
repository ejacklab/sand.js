"""Use the D3 loader and the existing, unchanged Study 01 GLES harness."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
PBR = HERE.parent / "d3-02-pbr"
sys.path.extend([str(D3), str(PBR)])
