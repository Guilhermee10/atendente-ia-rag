"""Testes do mascaramento de dados pessoais. Rode: python -m unittest test_privacidade -v"""
import unittest

from privacidade import Mascarador, mascarar


class MascararTests(unittest.TestCase):
    def test_mascara_cpf_com_e_sem_pontuacao(self):
        for texto in ["meu cpf é 123.456.789-00", "meu cpf é 12345678900"]:
            resultado = mascarar(texto)
            self.assertNotIn("789", resultado)
            self.assertIn("[CPF_", resultado)

    def test_mesmo_cpf_vira_o_mesmo_marcador(self):
        a = mascarar("cpf 123.456.789-00")
        b = mascarar("cpf 12345678900")
        self.assertEqual(a.split()[-1], b.split()[-1])

    def test_cpfs_diferentes_viram_marcadores_diferentes(self):
        a = mascarar("cpf 123.456.789-00")
        b = mascarar("cpf 987.654.321-00")
        self.assertNotEqual(a, b)

    def test_mascara_telefone_email_e_cep(self):
        texto = "liga no (75) 99999-0000, manda pra ana@email.com, cep 48000-000"
        resultado = mascarar(texto)
        for dado in ["99999", "ana@email.com", "48000-000"]:
            self.assertNotIn(dado, resultado)
        self.assertIn("[TELEFONE_", resultado)
        self.assertIn("[EMAIL_", resultado)
        self.assertIn("[CEP_", resultado)

    def test_nao_mexe_em_pedidos_e_precos(self):
        texto = "quero 2 camisetas e 1 whey de R$ 129,90"
        self.assertEqual(mascarar(texto), texto)

    def test_desmascarar_devolve_o_valor_original(self):
        m = Mascarador()
        seguro = m.mascarar("meu telefone é 75 99999-0000")
        resposta_da_ia = f"Certo, vamos ligar para {seguro.split('é ')[-1]}."
        self.assertEqual(m.desmascarar(resposta_da_ia), "Certo, vamos ligar para 75 99999-0000.")


if __name__ == "__main__":
    unittest.main()
