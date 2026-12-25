import tempfile
import unittest
from pos import Register, Ledger, Path


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'test.json'
        self.p = Register(Ledger(self.path))
        self.p.enter('A','2')

    def sale(self):
        self.p.enter('B','1')
        return self.p.finish('20')

    def test_change(self):
        key = self.sale()
        data = Ledger(self.path).data
        r = data['records'][key]
        self.assertEqual((r['total'],r['cash']-r['total'],data['stock']['A']),(1500,500,18))

    def test_short(self):
        self.assertRaises(ValueError,self.p.finish,'8.99')
        self.assertFalse(self.path.exists())
        self.assertEqual(self.p.finish('9'),'S001')

    def test_limit(self):
        self.assertRaises(ValueError,self.p.enter,'A','19')
        self.assertEqual(self.p.basket.total(),900)

    def test_input(self):
        for s,q in [('X','2'),('B','0'),('A','-2'),('B','1.5')]:
            self.assertRaises(ValueError,self.p.enter,s,q)

    def test_original(self):
        self.assertRaises(ValueError,self.p.start,'S999')
        self.p.start(self.sale())
        self.assertRaises(ValueError,self.p.enter,'C','1')

    def test_partial(self):
        key = self.sale()
        self.p.start(key)
        self.p.enter('A','1')
        self.assertRaises(ValueError,self.p.enter,'A','2')
        self.assertEqual(self.p.finish(),'R002')
        p = Register(Ledger(self.path))
        self.assertEqual(p.ledger.data['stock']['A'],19)
        p.start(key)
        self.assertRaises(ValueError,p.enter,'A','2')
        p.enter('A','1')
        p.finish()
        p.start(key)
        self.assertRaises(ValueError,p.enter,'A','1')

    def test_price(self):
        self.p.start(self.sale())
        self.p.catalog = {'A': ('Milk',999)}
        self.p.enter('A','1')
        self.assertEqual(self.p.basket.total(),450)

    def test_cancel(self):
        self.p.start()
        self.assertRaises(ValueError,self.p.finish,'20')
        self.assertEqual(self.p.ledger.data['stock']['A'],20)

    def test_failure(self):
        self.path.with_suffix('.tmp').mkdir()
        self.assertRaises(OSError,self.p.finish,'10')
        self.assertFalse(self.p.ledger.data['records'])
        self.assertEqual(self.p.basket.total(),900)


if __name__ == '__main__':
    unittest.main()
