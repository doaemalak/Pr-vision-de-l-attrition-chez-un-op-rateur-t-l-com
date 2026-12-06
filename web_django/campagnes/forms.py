from django import forms

OUI_NON = [("No", "Non"), ("Yes", "Oui")]
SERVICE_NET = [("No", "Non"), ("Yes", "Oui"), ("No internet service", "Pas d'internet")]


def choix(*valeurs):
    return [(v, v) for v in valeurs]


class ClientForm(forms.Form):
    tenure = forms.IntegerField(label="Ancienneté (mois)", min_value=0, max_value=120, initial=2)
    MonthlyCharges = forms.FloatField(label="Facture mensuelle ($)", min_value=0, max_value=500, initial=70)
    TotalCharges = forms.FloatField(label="Total facturé ($)", min_value=0, max_value=100000, initial=140)
    Contract = forms.ChoiceField(label="Contrat", choices=[("Month-to-month", "Mensuel"), ("One year", "1 an"),
                                                           ("Two year", "2 ans")])
    InternetService = forms.ChoiceField(label="Internet", choices=[("Fiber optic", "Fibre"), ("DSL", "ADSL"),
                                                                   ("No", "Aucun")])
    PaymentMethod = forms.ChoiceField(label="Moyen de paiement", choices=choix(
        "Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"))
    PaperlessBilling = forms.ChoiceField(label="Facture électronique", choices=OUI_NON, initial="Yes")
    TechSupport = forms.ChoiceField(label="Support technique", choices=SERVICE_NET)
    OnlineSecurity = forms.ChoiceField(label="Sécurité en ligne", choices=SERVICE_NET)
    OnlineBackup = forms.ChoiceField(label="Sauvegarde en ligne", choices=SERVICE_NET)
    DeviceProtection = forms.ChoiceField(label="Protection de l'appareil", choices=SERVICE_NET)
    StreamingTV = forms.ChoiceField(label="TV en streaming", choices=SERVICE_NET)
    StreamingMovies = forms.ChoiceField(label="Films en streaming", choices=SERVICE_NET)
    PhoneService = forms.ChoiceField(label="Ligne téléphonique", choices=OUI_NON, initial="Yes")
    MultipleLines = forms.ChoiceField(label="Lignes multiples", choices=OUI_NON + [("No phone service",
                                                                                 "Pas de ligne")])
    gender = forms.ChoiceField(label="Genre", choices=[("Female", "Femme"), ("Male", "Homme")])
    SeniorCitizen = forms.TypedChoiceField(label="Client senior", choices=[(0, "Non"), (1, "Oui")], coerce=int)
    Partner = forms.ChoiceField(label="En couple", choices=OUI_NON)
    Dependents = forms.ChoiceField(label="Personnes à charge", choices=OUI_NON)


class LotForm(forms.Form):
    fichier = forms.FileField(label="Fichier CSV des clients (mêmes colonnes que le jeu Telco)")
    budget = forms.FloatField(label="Budget de la campagne ($)", min_value=20, initial=10000)
