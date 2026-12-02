from django.shortcuts import render
from google.genai import errors

from .forms import PerguntaForm
from .services import responder


def conversar(request):
    contexto = {"form": PerguntaForm()}

    if request.method == "POST":
        form = PerguntaForm(request.POST)
        contexto["form"] = form
        if form.is_valid():
            pergunta = form.cleaned_data["pergunta"]
            try:
                resposta, trechos = responder(pergunta)
            except errors.APIError as erro:
                if erro.code not in (429, 503):
                    raise
                resposta, trechos = "Estamos com instabilidade. Tente de novo em instantes.", []
            contexto.update(pergunta=pergunta, resposta=resposta, trechos=trechos)

    return render(request, "atendente/conversar.html", contexto)