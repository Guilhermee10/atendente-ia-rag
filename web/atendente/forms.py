from django import forms


class PerguntaForm(forms.Form):
    pergunta = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={"placeholder": "Digite sua pergunta...", "autofocus": True}),
    )