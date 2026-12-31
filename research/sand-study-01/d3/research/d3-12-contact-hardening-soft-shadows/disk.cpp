// Independent ray integral over a uniform light disk in the source tangent plane.
// The axes are horizontal x, horizontal grid row, and vertical height.
#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>

namespace {
struct Crossing {
    int x, y, offset, stride;
    double fraction, rise;
};

// Every projected triangle edge lies on integer x, y or x+y. Ground minus
// ray height is affine between successive crossings. A strict positive
// difference at either endpoint detects penetration, including immediate
// entry into a rising face at zero lift. Exact grazing counts as visible.
void trace(std::vector<Crossing>& path, int w, int rows, double dx, double dy,
           double dz, double maxRise) {
    path.clear();
    constexpr double inf = std::numeric_limits<double>::infinity();
    const double sx = dx == 0 ? inf : 1 / std::abs(dx);
    const double sy = dy == 0 ? inf : 1 / std::abs(dy);
    const double sd = dx + dy == 0 ? inf : 1 / std::abs(dx + dy);
    int i = 1, j = 1, k = 1;
    for (;;) {
        const double tx = i*sx, ty = j*sy, td = k*sd;
        const double t = std::min({tx,ty,td});
        if (!std::isfinite(t) || t*dz > maxRise) return;
        const double a = t*dx, b = t*dy;
        if (std::abs(a) > w-1+1e-10 || std::abs(b) > rows-1+1e-10) return;

        // Treat exact vertex hits as a single vertex, including the outer
        // corners where an incident interpolation edge may be outside.
        int x = int(std::round(a)), y = int(std::round(b)), stride = 0;
        double f = 0;
        if (std::abs(x-a) > 1e-10 || std::abs(y-b) > 1e-10) {
            if (tx == t) {
                y = int(std::floor(b));
                stride = w;
                f = b-y;
            } else if (ty == t) {
                x = int(std::floor(a));
                stride = 1;
                f = a-x;
            } else {
                x = int(std::floor(a));
                y = (dx+dy > 0 ? k : -k)-x;
                stride = 1-w;
                f = a-x;
            }
        }
        path.push_back({x,y,x+w*y,stride,f,t*dz});
        i += tx == t;
        j += ty == t;
        k += td == t;
    }
}

bool blocked(const float* h, int w, int rows, int p, double lift,
             double ceiling, const std::vector<Crossing>& path) {
    const int x = p%w, y = p/w;
    const double z = h[p]+lift;
    for (const auto& edge : path) {
        const int a = x+edge.x, b = y+edge.y;
        if (z+edge.rise > ceiling || a < 0 || b < 0 || a >= w || b >= rows)
            break;
        // The field is convex in plan. After the ray exits it cannot return.
        if ((edge.stride == w && b == rows-1) ||
            (edge.stride != w && edge.stride && a == w-1) ||
            (edge.stride < 0 && b == 0)) break;
        const float* start = h+(p+edge.offset);
        const double first = *start;
        if (first+edge.fraction*(start[edge.stride]-first) > z+edge.rise)
            return true;
    }
    return false;
}
} // namespace

// Finite row-major field, receive at vertex indices, open outside. Cell and
// lift use world units. Angles in radians. Disk must be above the horizon.
// Invalid parameters return NaN so they cannot masquerade as unblocked light.
extern "C" void disk(const float* h, int w, int rows, double cell,
                     const int* idx, int count, int samples, double elevation,
                     double azimuth, double radius, double lift, float* out) {
    if (count <= 0) return;
    std::fill_n(out,count,std::numeric_limits<float>::quiet_NaN());
    if (w < 2 || rows < 2 || cell <= 0 || samples <= 0 || lift < 0 ||
        radius < 0 || elevation <= radius || elevation > std::acos(0.) ||
        !std::isfinite(cell+elevation+azimuth+radius+lift)) return;
    const double ceiling = *std::max_element(h,h+w*rows);
    double minZ = ceiling;
    for (int r = 0; r < count; ++r) {
        if (idx[r] < 0 || idx[r] >= w*rows) return;
        minZ = std::min(minZ,h[idx[r]]+lift);
    }
    const double ce = std::cos(elevation), se = std::sin(elevation);
    const double ca = std::cos(azimuth), sa = std::sin(azimuth);
    std::vector<Crossing> path;
    std::vector<int> hits(count);
    if (radius == 0) samples = 1;
    for (int i = 0; i < samples; ++i) {
        const double distance = std::tan(radius)*std::sqrt((i+.5)/samples);
        const double angle = (i+.5)*2.39996322972865332;
        const double side = distance*std::cos(angle), up = distance*std::sin(angle);
        const double dx = (ce-se*up)*ca-side*sa;
        const double dy = (ce-se*up)*sa+side*ca;
        trace(path,w,rows,dx,dy,cell*(se+ce*up),ceiling-minZ);
        for (int r = 0; r < count; ++r)
            hits[r] += blocked(h,w,rows,idx[r],lift,ceiling,path);
    }
    for (int r = 0; r < count; ++r)
        out[r] = float(1.-double(hits[r])/samples);
}
