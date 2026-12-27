"""Tests hors ligne. Chaque test dispose de son propre dossier temporaire."""
import csv
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
import atlas
import commun
import datacenter
import inventaire
import routeur
import sante
from bonus import webex


@pytest.fixture(autouse=True)
def isoler(tmp_path, monkeypatch):
    def interdit(*args, **kwargs):
        pytest.fail("Un appel HTTP réel a été tenté pendant le test.")
    monkeypatch.setattr(requests.Session, "request", interdit)
    for module in (commun, routeur, inventaire, sante, datacenter):
        monkeypatch.setattr(module, "PLAN_B", True)
    for module in (commun, routeur, datacenter):
        monkeypatch.setattr(module, "ETUDIANT", "E63")
    for module in (commun, inventaire, sante):
        monkeypatch.setattr(module, "DOSSIER", tmp_path)
    monkeypatch.setattr(atlas, "ETAT_ACI", tmp_path / "aci.json")
    monkeypatch.setattr(routeur, "etat_local", lambda: tmp_path / "loop.json")
    monkeypatch.setenv("PLAN_B_ROUTEUR", "1")
    monkeypatch.setenv("WEBEX_TOKEN", "fictif")
    dossier = tmp_path / "planb"
    dossier.mkdir()
    exemples = {
        "restconf_interfaces": {"ietf-interfaces:interfaces": {"interface": [{"name": "Loopback0"}]}},
        "dnac_network_device": {"response": [{"hostname": "sw1", "reachabilityStatus": "Reachable"}]},
        "dnac_network_health": {"response": [{"healthScore": 100, "totalCount": 1, "goodCount": 1}]},
        "dnac_client_health": {"response": [{"siteId": "global", "scoreDetail": [
            {"scoreCategory": {"value": t}, "clientCount": 0, "scoreValue": -1}
            for t in ("WIRED", "WIRELESS")]}]},
        "dnac_issues": {"response": []},
    }
    for nom, contenu in exemples.items():
        (dossier / (nom + ".json")).write_text(json.dumps(contenu), encoding="utf-8")


def commande(nom):
    sys.argv = ["atlas.py", nom]
    atlas.main()


def test_inventaire(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["atlas.py", "inventaire"])
    atlas.main()
    with (tmp_path / "inventaire.csv").open(encoding="utf-8-sig") as fichier:
        lignes = list(csv.reader(fichier, delimiter=";"))
    assert len(lignes) == 2 and lignes[1][0] == "sw1" and lignes[1][-1] == "Reachable"


def test_sante(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["atlas.py", "sante"])
    atlas.main()
    texte = (tmp_path / "rapport_sante.md").read_text(encoding="utf-8")
    assert "Aucune alerte" in texte and texte.count("aucun client") == 2
    assert "Aucun incident ouvert" in texte


@pytest.mark.parametrize("score,seuil,alerte", [(79, 80, True), (80, 80, False), (95, 100, True)])
def test_seuil(score, seuil, alerte):
    texte = sante.rapport([], {"healthScore": score}, [], [], seuil, "Test")
    assert ("sous le seuil" in texte) == alerte


def test_incidents():
    incidents = [{"name": nom, "priority": p, "status": etat} for nom, p, etat in
                 [("lent", "P3", "active"), ("lien", "P2", "open"),
                  ("panne", "P1", "active"), ("ancien", "P1", "closed")]]
    texte = sante.rapport([{"hostname": "sw2", "reachabilityStatus": "Unreachable"}],
                          {"healthScore": 100}, [], incidents, 80, "Test")
    assert "injoignable : sw2" in texte and "ancien" not in texte
    assert "Incident P1" in texte and "Incident P2" in texte and "Incident P3" not in texte
    section = texte.split("## Incidents ouverts")[1]
    assert section.index("panne") < section.index("lien") < section.index("lent")


def test_cycle_idempotent(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [])
    commande("etat")
    assert "Atlas-E63 absent" in capsys.readouterr().out
    commande("deployer")
    avant = atlas.tenant_local()
    assert routeur.conforme(routeur.trouver())
    assert routeur.adresse_loopback() == "10.100.63.1"
    assert avant == datacenter.modele_tenant()
    commande("deployer")
    assert capsys.readouterr().out.count("déjà là") == 2
    assert atlas.tenant_local() == avant
    assert [i["name"] for i in routeur.interfaces()] == ["Loopback0", "Loopback163"]
    commande("nettoyer")
    commande("nettoyer")
    assert atlas.tenant_local() is None and routeur.trouver() is None
    assert routeur.interfaces() == [{"name": "Loopback0"}]


def test_modele_ansible():
    modele = json.loads(Path(__file__).with_name("tenant.json").read_text(encoding="utf-8"))
    assert modele == datacenter.modele_tenant()
    modele["fvTenant"]["children"][2]["vzFilter"]["children"][0]["vzEntry"]["attributes"]["dToPort"] = "80"
    with pytest.raises(SystemExit):
        datacenter.comparer(datacenter.modele_tenant(), modele)


def test_webex_simule(monkeypatch):
    post = Mock(return_value={"id": "test"})
    monkeypatch.setattr(webex, "appel", post)
    webex.envoyer("# Santé", "espace-test")
    assert post.call_args.args == ("POST", "messages")
    assert post.call_args.kwargs["data"]["roomId"] == "espace-test"
    assert post.call_args.kwargs["files"]["files"][1] == "# Santé".encode()


def test_webex_refuse_vide():
    with pytest.raises(SystemExit):
        webex.envoyer("", "espace-test")
