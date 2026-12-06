from django.urls import path

from . import views

urlpatterns = [
    path("", views.client, name="client"),
    path("campagne/", views.lot, name="lot"),
    path("campagne/<int:pk>/ciblage.csv", views.ciblage, name="ciblage"),
    path("historique/", views.historique, name="historique"),
    path("surveillance/", views.surveillance, name="surveillance"),
]
