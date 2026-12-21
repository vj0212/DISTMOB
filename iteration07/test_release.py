"""Check the release against the raw simulation records."""
import base64
import csv
import gzip
import json
import unittest
import numpy as np
from mobility07 import HERE, OUT, choose, summarize, DEV, TEST, METHODS


def read(name):
    with (OUT/name).open() as f:
        return list(csv.reader(f))[1:]


class Release(unittest.TestCase):
    def setUp(self):
        self.lock = json.loads((OUT/'lock.json').read_text())
        self.rows = read('confirmation.csv')

    def test_freeze(self):
        self.assertTrue(set(DEV).isdisjoint(TEST))
        dev = [(int(s),m,int(i),float(w),float(v))
               for s,m,i,w,v in read('development.csv')]
        self.assertEqual(choose(dev)[0], self.lock)
        with self.assertRaises(ValueError):
            choose(dev[1:])

    def test_confirmation(self):
        self.assertEqual(summarize(self.rows,self.lock),json.loads((OUT/'summary.json').read_text()))
        for r in self.rows:
            self.assertAlmostEqual(float(r[9]),int(r[7])/int(r[5]))
        with self.assertRaises(ValueError):
            summarize(self.rows[:-1],self.lock)
        self.rows[0][4] = '-1'
        with self.assertRaises(ValueError):
            summarize(self.rows,self.lock)

    def test_replay(self):
        html = (HERE.parent/'DISTMOB.html').read_text(encoding='utf8')
        data = json.loads(html.split('const data=',1)[1].split(';\nconst $=',1)[0])
        self.assertEqual(data['study'],summarize(self.rows,self.lock))
        self.assertEqual(set(data['models']),set(METHODS))
        for m,item in data['models'].items():
            def unpack(k):
                return np.frombuffer(gzip.decompress(base64.b64decode(item[k])),np.uint8).reshape(-1,24)
            row, = [r for r in self.rows if r[:4]==['1101',m,'0','clean']]
            ap = unpack('ap')
            self.assertEqual(ap.shape,(241,24))
            self.assertTrue((np.sort(ap[1:],axis=1)==np.repeat(np.arange(6),4)).all())
            self.assertEqual((ap[1:]!=ap[:-1]).mean(),float(row[10]))
            self.assertEqual(unpack('drop').sum(),int(row[7]))
            self.assertEqual(unpack('queue')[-1].sum(),int(row[8]))
            self.assertLessEqual(unpack('queue').max(),64)
