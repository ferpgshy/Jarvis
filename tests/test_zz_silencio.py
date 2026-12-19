"""Roda por último: confere que nenhum teste tentou tocar som (ver test_00_silencio)."""
import sys, unittest


class NinguemTocou(unittest.TestCase):
    def test_ninguem_tocou(s):
        m = sys.modules.get("test_00_silencio") or sys.modules.get("tests.test_00_silencio")
        if m: s.assertEqual(m.TENTOU, [])


if __name__ == "__main__": unittest.main()
