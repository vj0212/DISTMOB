import json
import unittest
import numpy as np
from field import K,initialize,components,objective,sources,reference,survey,complex_field
from experiment import OUT,GRID,radio
from analysis06 import summary,queue_check
from volume import training_inputs,survey3,spherical,SEEDS3
from experiment import SEEDS


class FieldTests(unittest.TestCase):
    def test_laplacian(self):
        x = np.array([[.3,-.7],[.6,.1]])
        h = 1e-4
        p = initialize(14)
        omega,b,w = p
        exact = (np.sin(K*x@omega+b)*(1-(omega**2).sum(0)))@w
        centered = components(x,p)
        numerical = sum(components(x+v,p)+components(x-v,p)-2*centered
                        for v in np.eye(2)*h)/(K*h)**2
        np.testing.assert_allclose(numerical+centered,exact,atol=1e-6)

    def test_gradient_including_physics(self):
        rng = np.random.default_rng(123)
        for dim in [2,3]:
            p,c = training_inputs(9,dim)
            x = rng.normal(size=(8,dim))
            y = rng.normal(size=(8,12))
            def loss():
                return objective(p,x,y,c,.7,1.15)
            for a,g in zip(p,loss()[1]):
                index = np.unravel_index(abs(g).argmax(),g.shape)
                old = a[index]
                a[index] += 1e-6
                plus = loss()[0]
                a[index] = old-1e-6
                minus = loss()[0]
                a[index] = old
                self.assertAlmostEqual((plus-minus)/2e-6,g[index],places=6)

    def test_reference_pde(self):
        src = sources(802)
        h = 1e-4
        for dim,fn in [(2,reference),(3,spherical)]:
            x = np.zeros((2,dim))
            x[:,0] = [-.4,.2]
            center = fn(x,src)
            lap = sum(fn(x+v,src)+fn(x-v,src)-2*center for v in np.eye(dim)*h)/(h*K)**2
            np.testing.assert_allclose(lap,-center,atol=1e-6)

    def test_plane_wave_zero_residual(self):
        params = initialize(45)
        params[0][:] /= np.linalg.norm(params[0],axis=0)
        x = GRID[:15]
        loss,_ = objective(params,x,components(x,params),GRID[20:60],1.)
        self.assertLess(loss,1e-26)

    def test_probe_pairing(self):
        src = sources(801)
        x,y = survey(801,24,src)
        a,b = survey(801,64,src)
        np.testing.assert_array_equal(x,a[:24])
        np.testing.assert_array_equal(y,b[:24])
        self.assertGreater(np.linalg.norm(src[0],axis=2).min(),np.sqrt(2))

    def test_volume_pairing(self):
        self.assertFalse(set(SEEDS)&set(SEEDS3))
        x,y,z = survey3(901,sources(901))
        np.testing.assert_allclose(y[:32],z[:32])
        self.assertEqual(set(x[:,2]),{0.,-.25,.25})

    def test_ns3_conservation_and_tick_bias(self):
        rows = queue_check()
        self.assertEqual(len(rows),3)
        for row in rows:
            for k in ['delivered','pending','dropped']:
                self.assertEqual(row[k],row['ns_'+k])
            self.assertTrue(0 <= row['delay']-row['ns_delay'] <= 10)

    def test_checkpoint(self):
        with np.load(OUT/'example.npz') as d:
            params = [d[k] for k in ['omega','bias','weights']]
            pred = complex_field(GRID,params)
            np.testing.assert_allclose(radio(pred),radio(pred*np.exp(1j*.72)))
            self.assertTrue(np.isfinite(pred).all())

    def test_results(self):
        self.assertEqual(summary(),json.loads((OUT/'summary.json').read_text()))

    def test_survey_adapter(self):
        import csv
        from tempfile import NamedTemporaryFile
        from validate_survey import score,read_survey
        x,y = survey(970,28,sources(970))
        with NamedTemporaryFile(mode='w',newline='') as f:
            w = csv.writer(f)
            w.writerow(['x_m','y_m','split']+[f'{a}{i}' for i in range(6) for a in ['re','im']])
            for j,(p,v) in enumerate(zip(x,y)):
                w.writerow([*p,'fit' if j<24 else 'test',*np.stack((v.real,v.imag),1).ravel()])
            f.flush()
            self.assertTrue(np.isfinite(score(f.name,1.)['pinn']).all())
            w.writerow([*x[0],'test',*([0]*12)])
            f.flush()
            with self.assertRaises(ValueError):
                read_survey(f.name,1.)

    def test_volume_report(self):
        from volume_summary import report
        self.assertEqual(report(),json.loads((OUT/'volume.json').read_text()))

    def test_first_volume_replay(self):
        import csv
        from volume import run
        with (OUT/'volume.csv').open() as f:
            expected = [r for r in csv.reader(f) if r[0]=='901']
        actual = run(901)
        self.assertEqual(len(expected),len(actual))
        for a,b in zip(actual,expected):
            self.assertEqual(a[1],b[1])
            np.testing.assert_allclose(a[2:],list(map(float,b[2:])),atol=1e-8,rtol=1e-7)
