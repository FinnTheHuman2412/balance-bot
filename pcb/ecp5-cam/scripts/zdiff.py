# 2-D finite-difference Laplace solver for an edge-coupled microstrip pair over a plane, with solder mask.
# usage: pvenv/bin/python scripts/zdiff.py   (prints Zdiff for a sweep; defaults = JLC 7628 4-layer, L1 over L2)
# Used for the USB pair: 0.30 / 0.20 mm -> 90.5 ohm (requirements.md, routing stage 2a).
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl, sys
def solve(w, s, h=0.2104, t=0.035, er=4.4, tm=0.015, erm=3.8, d=0.005, mask=True):
    W = 2*w + s + 8*h + 2.0; Ht = h + t + 1.5            # box: walls far enough
    nx, ny = int(W/d), int(Ht/d)
    x = (np.arange(nx)+0.5)*d - W/2; y = (np.arange(ny)+0.5)*d   # y=0 ground
    X, Y = np.meshgrid(x, y)
    eps = np.ones((ny, nx)); eps[Y < h] = er
    xl0, xl1 = -s/2-w, -s/2; xr0, xr1 = s/2, s/2+w
    cond = np.zeros((ny, nx)); onL = (Y>=h)&(Y<=h+t)&(X>=xl0)&(X<=xl1); onR = (Y>=h)&(Y<=h+t)&(X>=xr0)&(X<=xr1)
    if mask:   # conformal mask: tm over traces and over the laminate between/around
        m = (Y>=h)&(Y<h+tm); eps[m] = erm
        for a,b in ((xl0,xl1),(xr0,xr1)):
            eps[(Y>=h)&(Y<h+t+tm)&(X>=a-tm)&(X<=b+tm)] = erm
    fixed = onL|onR; V = np.zeros((ny,nx)); V[onL]=1.0; V[onR]=-1.0
    res = []
    for E in (eps, np.ones_like(eps)):
        N = nx*ny; idx = np.arange(N).reshape(ny,nx)
        rows=[]; cols=[]; vals=[]; rhs=np.zeros(N)
        # bottom row neighbours ground (V=0) at y=0 boundary; top/side walls V=0
        for (di,dj) in ((1,0),(-1,0),(0,1),(0,-1)):
            i0 = np.arange(ny)[:,None]; j0 = np.arange(nx)[None,:]
            I = np.broadcast_to(i0, (ny,nx)); J = np.broadcast_to(j0,(ny,nx))
            I2 = I+di; J2 = J+dj; inside = (I2>=0)&(I2<ny)&(J2>=0)&(J2<nx)
            e2 = np.where(inside, E[np.clip(I2,0,ny-1), np.clip(J2,0,nx-1)], E)
            ef = 2*E*e2/(E+e2)
            rows.append(idx.ravel()); cols.append(idx.ravel()); vals.append(-ef.ravel())
            m = inside.ravel()
            rows.append(idx.ravel()[m]); cols.append(idx[np.clip(I2,0,ny-1), np.clip(J2,0,nx-1)].ravel()[m]); vals.append(ef.ravel()[m])
        A = sp.csr_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))), shape=(N,N))
        f = fixed.ravel(); free = ~f
        b = -A[free][:, f] @ V.ravel()[f]
        sol = V.ravel().copy(); sol[free] = spl.spsolve(A[free][:, free].tocsc(), b)
        Vs = sol.reshape(ny,nx)
        # charge on left conductor: Gauss over a contour = sum of flux from conductor cells into free neighbours
        Q = 0.0
        for (di,dj) in ((1,0),(-1,0),(0,1),(0,-1)):
            I,J = np.nonzero(onL); I2=I+di; J2=J+dj
            ok=(I2>=0)&(I2<ny)&(J2>=0)&(J2<nx); I,J,I2,J2=I[ok],J[ok],I2[ok],J2[ok]
            nb = ~fixed[I2,J2]; I,J,I2,J2 = I[nb],J[nb],I2[nb],J2[nb]
            ef = 2*E[I,J]*E[I2,J2]/(E[I,J]+E[I2,J2])
            Q += np.sum(ef*(Vs[I,J]-Vs[I2,J2]))
        res.append(Q*8.854e-12)     # C per m for 1 V on L (odd mode: L at +1, R at -1)
    C, C0 = res; c = 299792458.0
    Zodd = 1/(c*np.sqrt(C*C0)); return 2*Zodd, C/C0
if __name__ == '__main__':
    for w, s in [(0.15,0.15),(0.15,0.2),(0.18,0.15),(0.18,0.2),(0.2,0.15),(0.2,0.2),(0.2,0.25),(0.22,0.2)]:
        z, ee = solve(w, s); print(f'w {w:.2f} s {s:.2f}  Zdiff {z:5.1f} ohm  eff {ee:.2f}')
    z, _ = solve(0.3477, 4.0); print('check single-ended ~50 ohm trace (w 0.3477): Zodd->Z0 =', round(z/2,1))
