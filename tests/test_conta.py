"""A conta do site (site/api/conta): roda os testes em JavaScript junto com os outros."""
import pathlib, shutil, subprocess, unittest
AQUI = pathlib.Path(__file__).resolve().parent

@unittest.skipUnless(shutil.which("node"), "sem node")
class Conta(unittest.TestCase):
    def test_conta(s):
        r = subprocess.run(["node", "--test", str(AQUI / "conta.test.js")], capture_output=True, text=True, encoding="utf-8", timeout=120)
        s.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-2000:])
    def test_catalogo(s):
        r = subprocess.run(["node", "--test", str(AQUI / "catalogo.test.js")], capture_output=True, text=True, encoding="utf-8", timeout=120)
        s.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-2000:])

if __name__ == "__main__": unittest.main()
