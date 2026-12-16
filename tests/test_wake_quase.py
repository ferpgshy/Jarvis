"""Quando o "Ei Jarvis" fica logo abaixo da sensibilidade, confere a voz do dono uma vez (no pico) e atende se for ele."""
import pathlib, sys, unittest
AQUI = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(AQUI))
from ouvir import Quase, Locutor

def roda(notas, q=None, passo=0.08):
    q = q or Quase(0.24); conferir, mostrar = [], []
    for i, n in enumerate(notas):
        m, a = q.passo(n, [f"bloco{i}"], i * passo)
        if a: conferir.append((i, a))
        if m: mostrar.append((i, m))
    return conferir, mostrar

class QuaseAcerto(unittest.TestCase):
    def test_confere_uma_vez_com_o_audio_do_pico(s):
        notas = [0.0, 0.15, 0.22, 0.27, 0.26, 0.2, 0.18, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        conferir, mostrar = roda(notas)
        s.assertEqual(len(conferir), 1); s.assertEqual(conferir[0][1], ["bloco3"])  # o áudio de quando a nota foi 0,27
        s.assertGreaterEqual(conferir[0][0] * 0.08 - 3 * 0.08, 0.24 - 1e-9)  # só depois que o pico passou
        s.assertEqual([m for _, m in mostrar], [0.27])  # e o "quase ouvi" continua aparecendo uma vez
    def test_nota_baixa_nao_confere(s):
        conferir, mostrar = roda([0.0, 0.15, 0.2, 0.23, 0.2, 0.1, 0.0] + [0.0] * 10)
        s.assertEqual(conferir, []); s.assertEqual([m for _, m in mostrar], [0.23])
    def test_desligado_sem_voz_do_dono(s):
        conferir, _ = roda([0.0, 0.28, 0.29, 0.2, 0.1] + [0.0] * 10, Quase(0))
        s.assertEqual(conferir, [])
    def test_pico_subindo_espera(s):
        conferir, _ = roda([0.25, 0.26, 0.27, 0.28, 0.29, 0.1, 0.0, 0.0, 0.0, 0.0])
        s.assertEqual(conferir[0][1], ["bloco4"])
    def test_zera_depois_de_atender(s):
        q = Quase(0.24); roda([0.27, 0.27, 0.27, 0.27], q); q.zera()
        s.assertEqual((q.nota, q.conferido, q.audio), (0.0, False, None))

class LimiteDaVoz(unittest.TestCase):
    def test_log_real(s):
        """Notas tiradas do log do dono: as recusas que eram ele (repetiu logo depois e passou) e as de outras vozes."""
        dono = [0.30, 0.33, 0.35, 0.36, 0.38, 0.39, 0.39, 0.40, 0.41, 0.44, 0.52]
        outras = [0.07, 0.12, 0.15, 0.17, 0.17, 0.18, 0.21, 0.22, 0.25]
        s.assertTrue(all(p >= Locutor.TETO for p in dono)); s.assertTrue(all(p < Locutor.TETO for p in outras))
        s.assertGreater(Locutor.QUASE_VOZ, Locutor.TETO)  # quase-acerto pede voz mais parecida

if __name__ == "__main__": unittest.main()
