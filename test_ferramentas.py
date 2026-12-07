"""Testes das ferramentas do agente: código Python normal, sem chamar a IA.

Rode com:  python -m unittest test_ferramentas -v
"""
import unittest

from atendente_tools import calcular_total, formatar_reais


class CalcularTotalTests(unittest.TestCase):
    def test_soma_o_total(self):
        resultado = calcular_total(["camiseta dry fit"], [2])

        self.assertFalse(resultado["erro"])
        self.assertEqual(resultado["total"], 119.8)
        self.assertEqual(resultado["total_formatado"], "R$ 119,80")

    def test_soma_varios_produtos(self):
        resultado = calcular_total(["camiseta dry fit", "whey protein 900g"], [3, 1])

        self.assertEqual(resultado["total"], 309.6)

    def test_aceita_maiusculas_e_espacos(self):
        resultado = calcular_total(["  Camiseta Dry Fit "], [1])

        self.assertEqual(resultado["total"], 59.9)

    def test_recusa_estoque_insuficiente(self):
        resultado = calcular_total(["creatina 300g"], [1])

        self.assertTrue(resultado["erro"])
        self.assertIn("Estoque insuficiente", resultado["mensagem"])

    def test_recusa_listas_de_tamanhos_diferentes(self):
        resultado = calcular_total(["camiseta dry fit", "whey protein 900g"], [2])

        self.assertTrue(resultado["erro"])

    def test_recusa_quantidade_invalida(self):
        resultado = calcular_total(["camiseta dry fit"], [0])

        self.assertTrue(resultado["erro"])

    def test_recusa_produto_inexistente(self):
        resultado = calcular_total(["pizza"], [1])

        self.assertTrue(resultado["erro"])


class FormatarReaisTests(unittest.TestCase):
    def test_formata_no_padrao_brasileiro(self):
        self.assertEqual(formatar_reais(179.7), "R$ 179,70")
        self.assertEqual(formatar_reais(1234.5), "R$ 1.234,50")
        self.assertEqual(formatar_reais(0), "R$ 0,00")


if __name__ == "__main__":
    unittest.main()
