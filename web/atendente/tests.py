from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from google.genai import errors

from .models import ItemFAQ
from .services import buscar, responder

# Vetores de brinquedo: cada um "aponta" para um assunto diferente
VETOR_PAGAMENTO = [1.0, 0.0, 0.0]
VETOR_HORARIO = [0.0, 1.0, 0.0]
VETOR_FORA = [0.0, 0.0, 1.0]


class ItemFAQSaveTests(TestCase):
    """O save() só deve chamar a API quando o texto mudar."""

    @patch("atendente.models.gerar_embedding", return_value=VETOR_PAGAMENTO)
    def test_item_novo_gera_embedding(self, mock_embedding):
        item = ItemFAQ.objects.create(texto="Aceitamos pix.")

        mock_embedding.assert_called_once_with("Aceitamos pix.", "RETRIEVAL_DOCUMENT")
        self.assertEqual(item.embedding, VETOR_PAGAMENTO)

    @patch("atendente.models.gerar_embedding", return_value=VETOR_PAGAMENTO)
    def test_salvar_sem_mudar_o_texto_nao_chama_a_api(self, mock_embedding):
        item = ItemFAQ.objects.create(texto="Aceitamos pix.")
        mock_embedding.reset_mock()

        item.save()

        mock_embedding.assert_not_called()

    @patch("atendente.models.gerar_embedding", return_value=VETOR_PAGAMENTO)
    def test_mudar_o_texto_gera_embedding_de_novo(self, mock_embedding):
        item = ItemFAQ.objects.create(texto="Aceitamos pix.")
        mock_embedding.reset_mock()

        item.texto = "Aceitamos pix e cartão."
        item.save()

        mock_embedding.assert_called_once()


class BuscaERespostaTests(TestCase):
    """A busca, o corte de relevância e a montagem do prompt."""

    def setUp(self):
        with patch(
            "atendente.models.gerar_embedding",
            side_effect=[VETOR_PAGAMENTO, VETOR_HORARIO],
        ):
            ItemFAQ.objects.create(texto="Aceitamos pix.")
            ItemFAQ.objects.create(texto="Abrimos de segunda a sábado.")

    @patch("atendente.services.gerar_embedding", return_value=VETOR_HORARIO)
    def test_busca_traz_so_o_item_parecido(self, mock_embedding):
        trechos = buscar("vocês abrem domingo?")

        self.assertEqual(trechos, [(1.0, "Abrimos de segunda a sábado.")])

    @patch("atendente.services.client")
    @patch("atendente.services.gerar_embedding", return_value=VETOR_FORA)
    def test_pergunta_fora_do_assunto_nao_chama_o_llm(self, mock_embedding, mock_client):
        resposta, trechos = responder("qual o melhor time da Bahia?")

        self.assertEqual(trechos, [])
        self.assertIn("WhatsApp", resposta)
        mock_client.models.generate_content.assert_not_called()

    @patch("atendente.services.client")
    @patch("atendente.services.gerar_embedding", return_value=VETOR_HORARIO)
    def test_prompt_leva_o_contexto_e_a_pergunta(self, mock_embedding, mock_client):
        mock_client.models.generate_content.return_value.text = "Não abrimos domingo."

        resposta, trechos = responder("vocês abrem domingo?")

        self.assertEqual(resposta, "Não abrimos domingo.")
        prompt = mock_client.models.generate_content.call_args.kwargs["contents"]
        self.assertIn("<contexto>", prompt)
        self.assertIn("segunda a sábado", prompt)
        self.assertIn("vocês abrem domingo?", prompt)
        self.assertNotIn("Aceitamos pix", prompt)


class ConversarViewTests(TestCase):
    """A página: validação e tratamento de erros."""

    def setUp(self):
        self.url = reverse("conversar")

    @patch("atendente.views.responder")
    def test_pergunta_vazia_nao_chama_o_responder(self, mock_responder):
        resposta = self.client.post(self.url, {"pergunta": ""})

        self.assertEqual(resposta.status_code, 200)
        mock_responder.assert_not_called()

    @patch("atendente.views.responder")
    def test_pergunta_longa_demais_nao_chama_o_responder(self, mock_responder):
        resposta = self.client.post(self.url, {"pergunta": "a" * 501})

        self.assertEqual(resposta.status_code, 200)
        mock_responder.assert_not_called()

    @patch(
        "atendente.views.responder",
        return_value=("Aceitamos pix.", [(0.9, "Aceitamos pix.")]),
    )
    def test_mostra_a_resposta_e_as_fontes(self, mock_responder):
        resposta = self.client.post(self.url, {"pergunta": "aceita pix?"})

        self.assertContains(resposta, "Aceitamos pix.")
        self.assertContains(resposta, "Fontes usadas")

    @patch(
        "atendente.views.responder",
        side_effect=errors.ServerError(503, {"error": {"message": "lotado"}}),
    )
    def test_gemini_lotado_mostra_mensagem_amigavel(self, mock_responder):
        resposta = self.client.post(self.url, {"pergunta": "aceita pix?"})

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "instabilidade")

    @patch(
        "atendente.views.responder",
        side_effect=errors.ClientError(404, {"error": {"message": "modelo não existe"}}),
    )
    def test_erro_de_configuracao_nao_e_escondido(self, mock_responder):
        with self.assertRaises(errors.ClientError):
            self.client.post(self.url, {"pergunta": "aceita pix?"})