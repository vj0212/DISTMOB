"""Coordinate PINN with exact spatial derivatives for monochromatic complex fields."""
import numpy as np
from scipy.special import hankel1

K = 2*np.pi  # coordinates measured in wavelengths
WIDTH = 96
EPOCHS = 600


def sources(seed):
    rng = np.random.default_rng(seed)
    angle = rng.uniform(0,2*np.pi,(6,5))
    radius = rng.uniform(1.7,3.5,(6,5))
    xy = radius[...,None]*np.stack([np.cos(angle),np.sin(angle)],axis=-1)
    phase = np.exp(1j*rng.uniform(0,2*np.pi,(6,5)))
    return xy, phase


def reference(x, src, elevated=False):
    """Analytical exterior cylindrical sources, or slices through spherical waves."""
    xy, phase = src
    r = np.linalg.norm(x[:,None,None,:]-xy,axis=-1)
    if elevated:
        radius = np.sqrt(r*r+2.0**2)
        waves = 1.4*np.exp(1j*K*radius)/radius
    else:
        waves = 2.2*hankel1(0,K*r)
    return (waves*phase).sum(-1)


def survey(seed,n,src,elevated=False,noise=.05):
    rng = np.random.default_rng(seed+10000)
    x = rng.uniform(-1,1,(64,2))[:n]
    errors = rng.normal(size=(64,6,2))[:n]
    y = reference(x,src,elevated)+noise*(errors[...,0]+1j*errors[...,1])
    return x,y


def initialize(seed):
    rng = np.random.default_rng(seed+20000)
    angles = rng.uniform(0,2*np.pi,WIDTH)
    omega = np.stack([np.cos(angles),np.sin(angles)])*rng.uniform(.55,1.45,WIDTH)
    return [omega,rng.uniform(-np.pi,np.pi,WIDTH),rng.normal(0,.05,(WIDTH,12))]


def components(x,params):
    omega,b,w = params
    return np.sin(K*x@omega+b)@w


def complex_field(x,params):
    z = components(x,params)
    return z[:,:6]+1j*z[:,6:]


def objective(params,x,y,points,weight,ratio=1.):
    """Loss on real and imaginary channels, with (Laplacian + k²)u / K²."""
    omega,b,w = params
    z = K*x@omega+b
    h = np.sin(z)
    e = h@w-y
    loss = np.mean(e**2)
    d = 2*e/e.size
    dz = (d@w.T)*np.cos(z)
    grad = [K*x.T@dz,dz.sum(0),h.T@d]
    if weight:
        # Normalized Laplacian of sin(K x.omega + b) is -|omega|² sin(...).
        factor = ratio**2-(omega**2).sum(0)
        phase = K*points@omega+b
        s = np.sin(phase)
        residual = (s*factor)@w
        loss += weight*np.mean(residual**2)
        dr = 2*weight*residual/residual.size
        dh = dr@w.T
        dp = dh*np.cos(phase)*factor
        grad[0] += K*points.T@dp-2*omega*(dh*s).sum(0)
        grad[1] += dp.sum(0)
        grad[2] += (s*factor).T@dr
    return loss,grad


def fit(seed,x,y,weight=1.,ratio=1.,setup=None):
    params = initialize(seed)
    target = np.column_stack([y.real,y.imag])
    points = np.random.default_rng(seed+30000).uniform(-1,1,(128,2))
    if setup is not None:
        params,points = setup
    m,v = [[np.zeros_like(p) for p in params] for _ in range(2)]
    for t in range(1,EPOCHS+1):
        _,g = objective(params,x,target,points,weight,ratio)
        lr = .008 if t<=450 else .002
        for j,d in enumerate(g):
            m[j] = .9*m[j]+.1*d
            v[j] = .999*v[j]+.001*d*d
            params[j] -= lr*(m[j]/(1-.9**t))/(np.sqrt(v[j]/(1-.999**t))+1e-8)
    return params


def plane_basis(x):
    angles = K*np.arange(64)/64
    return np.exp(1j*K*x@np.stack([np.cos(angles),np.sin(angles)]))/8


def ridge(x,y):
    a = plane_basis(x)
    return a.conj().T@np.linalg.solve(a@a.conj().T+.01*np.eye(len(x)),y)
