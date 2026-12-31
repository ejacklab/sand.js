// Visibility of a uniform sky for a horizontal receiver on the Study 01 mesh.
// The open exterior contributes no *additional* blockers. Distances in the
// horizontal plane are measured in cells. Heights and cell use world units.
#include <algorithm>
#include <cmath>
#include <vector>

namespace {
struct Crossing {
    int x, y, offset, stride;
    double weight, rise;
};

// In projection the three triangle-edge families lie on integer x, y,
// and x+y. Between crossings both ray and ground height are affine.
// A strictly positive ground-minus-ray value must occur at an endpoint.
void trace(std::vector<Crossing>& path, int w, double u, double v,
           double slope, double radius) {
    path.clear();
    double ax = std::abs(u), ay = std::abs(v), ad = std::abs(u+v);
    int ix = 1, iy = 1, id = 1;
    while (true) {
        double tx = ix/ax, ty = iy/ay, td = id/ad;
        double t = std::min({tx,ty,td});
        if (t >= radius) break;
        int x, y, stride;
        double weight;
        if (t == tx) {
            x = u > 0 ? ix : -ix;
            y = int(std::floor(t*v));
            weight = t*v-y;
            stride = w;
        } else if (t == ty) {
            y = v > 0 ? iy : -iy;
            x = int(std::floor(t*u));
            weight = t*u-x;
            stride = 1;
        } else {
            x = int(std::floor(t*u));
            y = (u+v > 0 ? id : -id)-x;
            weight = t*u-x;
            stride = 1-w;
        }
        path.push_back({x,y,x+y*w,stride,weight,t*slope});
        ix += t == tx;
        iy += t == ty;
        id += t == td;
    }
}

bool blocked(const float* h, int w, int rows, int p,
             const std::vector<Crossing>& path, double dx, double dy, double rise) {
    const int x = p%w, y = p/w;
    const double start = h[p];
    for (const Crossing& edge : path) {
        int a = x+edge.x, b = y+edge.y;
        // Both ends of this edge must be present. After leaving the
        // rectangular domain a ray cannot hit the terrain again.
        if (a < 0 || a >= w-(edge.stride != w) ||
            b < (edge.stride < 0) || b >= rows-(edge.stride == w)) return false;
        const float* pair = h+p+edge.offset;
        double z = pair[0];
        if (z + edge.weight*(pair[edge.stride]-z) > start+edge.rise) return true;
    }
    // At the cutoff the ray can end strictly inside a triangle.
    dx += x;
    dy += y;
    if (dx < 0 || dy < 0 || dx > w-1 || dy > rows-1) return false;
    int i = std::min(int(dx), w-2), j = std::min(int(dy), rows-2);
    double s = dx-i, t = dy-j;
    const float* a = h+j*w+i;
    double z = s+t <= 1
        ? (1-s-t)*a[0] + s*a[1] + t*a[w]
        : (s+t-1)*a[w+1] + (1-s)*a[w] + (1-t)*a[1];
    return z > start+rise;
}
} // namespace

// Preconditions: a finite w x height grid (each dimension >= 2), valid
// row-major indices, samples > 0, cell > 0, radius > 0, out[count].
extern "C" void visibility(const float* h, int w, int height, float cell,
                           const int* indices, int count, int samples,
                           float radius, float* out) {
    std::vector<Crossing> path;
    std::vector<int> hits(count);
    for (int i = 0; i < samples; ++i) {
        // Uniform projected disk area is cosine measure on the hemisphere.
        double q = (i+.5)/samples, angle = (i+.5)*2.39996322972865332;
        double u = std::cos(angle), v = std::sin(angle);
        double slope = cell*std::sqrt((1-q)/q);
        trace(path,w,u,v,slope,radius);
        for (int k = 0; k < count; ++k)
            hits[k] += blocked(h,w,height,indices[k],path,radius*u,radius*v,radius*slope);
    }
    for (int k = 0; k < count; ++k)
        out[k] = float(1.-double(hits[k])/samples);
}
