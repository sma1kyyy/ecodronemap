import unittest
from offline_lab.georef import convert


class Registration(unittest.TestCase):
    def setUp(self):
        self.points = [dict(role='fit' if i < 4 else 'check', x_px=x, y_px=y,
                            lon=37+x*1e-6, lat=55-y*1e-6)
                       for i, (x, y) in enumerate([(0,0),(100,0),(100,100),(0,100),(22,17),(80,65)])]
        self.rows = [dict(x_px=50, y_px=50, id=3)]

    def test_order_and_precision(self):
        f = convert(self.rows, self.points, .1)['features'][0]
        self.assertEqual(f['properties']['id'], 3)
        for v, expected in zip(f['geometry']['coordinates'], [37.00005,54.99995]):
            self.assertAlmostEqual(v, expected, places=9)

    def test_invalid_control(self):
        for key, value in [('lon',37.1),('lat',float('nan')),('role','test'),('lon',37.0009)]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                convert(self.rows, self.points[:-1]+[dict(self.points[-1], **{key:value})], .1)

    def test_extrapolation(self):
        with self.assertRaises(ValueError):
            convert([dict(x_px=110,y_px=20)], self.points, .1)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            convert(self.rows, self.points+[self.points[0]], .1)

    def test_missing_check(self):
        with self.assertRaises(ValueError):
            convert(self.rows, self.points[:4], .1)


if __name__ == '__main__':
    unittest.main()
