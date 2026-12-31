"""Independent geometry and optical checks. All arrays have top-left origin."""
import numpy as np


LEVEL = -55.
HEIGHT, WIDTH = 1704,3031


def fresnel(c):
    # Polarization coefficients via the angle form of Fresnel's equations.
    i = np.arccos(c)
    t = np.arcsin(np.sin(i)/1.333)
    with np.errstate(invalid="ignore",divide="ignore"):
        return np.where(i==0, ((1.333-1)/(1.333+1))**2,
                        .5*((np.sin(i-t)/np.sin(i+t))**2+(np.tan(i-t)/np.tan(i+t))**2))


def pool(state, pitch):
    """Intersect camera rays with the pool independently of the world attachment's x,z."""
    bed = np.load(state/"eye/world.npy", mmap_mode="r")
    y,x = np.where(bed[:,:,1] < LEVEL)
    cs = np.sqrt(1-pitch*pitch)
    u = ((x+.5)/WIDTH*2-1)*836/5400
    v = (1-(y+.5)/HEIGHT*2)*470.25/5400
    d = np.stack((u,v*cs-pitch,-cs-v*pitch),axis=1)
    eye = np.array([0,5400*pitch,5400*cs])
    points = eye+(LEVEL-eye[1])*d/d[:,1,None]
    edge = np.minimum(300-np.abs(points[:,0]+400),220-np.abs(points[:,2]+400))
    use = edge>=0
    mask = np.zeros((HEIGHT,WIDTH),bool)
    mask[y[use],x[use]] = True
    d = d[use]
    d[:,1] *= -1
    d /= np.linalg.norm(d,axis=1,keepdims=True)
    return mask,points[use],d,float(edge[use].min())


def trace(top, origins, rays):
    """Walk grid lines AND cell diagonals. Height minus ray is linear between crossings."""
    x,z = origins[:,0]/1.13+1152,(origins[:,2]+1700)/1.13
    dx,dz = rays[:,0]/1.13,rays[:,2]/1.13
    # All selected rays head left and away in this study.
    if not (np.all(dx<0) and np.all(dz<0)):
        raise ValueError("Trace expects negative x and z directions")
    directions = np.stack((dx,dz,dx+dz))
    positions = np.stack((x,z,x+z))
    next_t = (np.ceil(positions)-1-positions)/directions
    hit = np.full(len(x),np.inf)
    active = np.arange(len(x))
    end = (top.max()-LEVEL)/rays[:,1]
    prev_t = np.zeros(len(x))
    i,j = np.floor(x).astype(int),np.floor(z).astype(int)
    a,b = x-i,z-j
    prev_gap = (top[j,i]*np.maximum(0,1-a-b)+top[j+1,i+1]*np.maximum(0,a+b-1)
                +top[j,i+1]*np.minimum(a,1-b)+top[j+1,i]*np.minimum(1-a,b))-LEVEL
    if np.any(prev_gap>0):
        raise ValueError("Pool point inside a grain")
    while len(active):
        k = np.argmin(next_t[:,active],axis=0)
        t = next_t[k,active]
        next_t[k,active] -= 1/directions[k,active]
        xx,zz = x[active]+t*dx[active],z[active]+t*dz[active]
        i,j = np.floor(xx).astype(int),np.floor(zz).astype(int)
        if min(i.min(),j.min())<0:
            raise ValueError("Ray left the sampled grid")
        a,b = xx-i,zz-j
        # Triangles are split along x+z=1 within each cell.
        h = (top[j,i]*np.maximum(0,1-a-b)+top[j+1,i+1]*np.maximum(0,a+b-1)
             +top[j,i+1]*np.minimum(a,1-b)+top[j+1,i]*np.minimum(1-a,b))
        gap = h-(LEVEL+t*rays[active,1])
        found = gap>=0
        ids = active[found]
        hit[ids] = prev_t[ids]+(t[found]-prev_t[ids])*(-prev_gap[ids])/(gap[found]-prev_gap[ids])
        prev_t[active],prev_gap[active] = t,gap
        active = active[(~found)&(t<end[active])]
    return hit


def geometry(state, pitch, mask, points, rays):
    # Deterministic stratified sample in row-major order.
    idx = np.linspace(0,len(points)-1,min(len(points),2000),dtype=int)
    top = np.fromfile(state/"eye/top.bin",np.float32).reshape(2560,2304)
    distance = trace(top,points[idx],rays[idx])
    world = np.load(state/"full/world.npy",mmap_mode="r")[:,::-1][mask]
    sample = world[idx]
    present = np.any(sample!=0,axis=1)
    agree = present & np.isfinite(distance)
    residual = np.linalg.norm(sample[agree]-points[idx][agree]-rays[idx][agree]*distance[agree,None],axis=1)
    # Independent projection of the mirror's visible terrain back to the pool pixel.
    valid = np.any(world!=0,axis=1)
    y,x = np.where(mask)
    cs = np.sqrt(1-pitch*pitch)
    virtual = world[valid].astype(float)
    virtual[:,1] = 2*LEVEL-virtual[:,1]
    X,Y,Z = virtual.T
    scale = 5400/(5400-pitch*Y-cs*Z)
    col = (.5+X*scale/1672)*WIDTH
    row = (.5-(cs*Y-pitch*Z)*scale/940.5)*HEIGHT
    error = np.hypot((col-x[valid]-.5)*2048/WIDTH,(row-y[valid]-.5)*1152/HEIGHT)
    half = np.load(state/"half/world.npy",mmap_mode="r")[:,::-1]
    lower = np.any(half[y//2,((x+.5)*1515/WIDTH).astype(int)]!=0,axis=1)
    return dict(rays=len(idx), matched_hits=int(agree.sum()), bank_pixels=int(valid.sum()),
                cpu_mismatches=int(np.count_nonzero(present!=np.isfinite(distance))),
                hit_distance_p95=float(np.percentile(residual,95)), mirror_reprojection_max_px=float(error.max()),
                half_nearest_disagreement_pct=float(100*np.mean(lower!=valid)))
