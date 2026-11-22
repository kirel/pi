import unittest
from calc import net_cents
class Tests(unittest.TestCase):
 def test_half_up(self): self.assertEqual(net_cents(101,50),51)
 def test_normal(self): self.assertEqual(net_cents(1000,10),900)
 def test_zero(self): self.assertEqual(net_cents(1000,0),1000)
 def test_invalid(self):
  with self.assertRaises(ValueError): net_cents(1000,101)
if __name__=="__main__": unittest.main()
