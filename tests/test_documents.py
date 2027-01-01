from agent_esgi.documents import (
    Page,
    decouper_par_page,
    lire_document,
    lire_dossier,
    nettoyer,
    retirer_animations,
)


def test_nettoyer_masque_les_donnees_personnelles():
    texte = nettoyer("Contact : prof@exemple.fr ou 06 12 34 56 78")
    assert "prof@exemple.fr" not in texte and "06 12" not in texte


def test_nettoyer_retire_le_numero_de_slide_et_recolle_les_mots():
    assert nettoyer("prob\ufffe\nabilité\n3 / 40") == "probabilité"


def test_animation_remplacee_par_la_slide_complete():
    pages = [
        Page("cours", 1, "Plan\nRAG"),
        Page("cours", 2, "Plan\nRAG\nAgents"),
        Page("cours", 3, "Conclusion"),
    ]
    assert [p.numero for p in retirer_animations(pages)] == [2, 3]


def test_animation_ne_compare_pas_deux_documents():
    pages = [Page("a", 1, "Plan"), Page("b", 1, "Plan complet")]
    assert retirer_animations(pages) == pages


def test_decoupage_long_ne_perd_aucun_mot():
    mots = [f"m{i}" for i in range(450)]
    chunks = decouper_par_page([Page("a", 1, " ".join(mots))], 200, 40)
    assert {m for c in chunks for m in c.texte.split()} == set(mots)
    assert all(len(c.texte.split()) <= 200 for c in chunks)


def test_dossier_absent_est_cree(tmp_path):
    assert lire_dossier(tmp_path / "docs") == []
    assert (tmp_path / "docs").is_dir()


def test_markdown_garde_les_numeros_de_page(tmp_path):
    fichier = tmp_path / "guide.md"
    fichier.write_text("# Guide\n\n## Page 2\n\nBonjour\n\n## Page 5\n\nSalut\n", encoding="utf-8")
    assert [(p.numero, p.texte) for p in lire_document(fichier)] == [(2, "Bonjour"), (5, "Salut")]


def test_secrets_masques():
    texte = nettoyer("le mot de passe suivant :\nAbc!2026\nNation 2 (code porte 12345)")
    assert "Abc!2026" not in texte and "12345" not in texte


def test_mot_de_passe_sans_secret_reste_lisible():
    assert nettoyer("Saisissez votre mot de passe MySkolae.") == "Saisissez votre mot de passe MySkolae."


def test_contacts_publics_gardes():
    texte = "admissions@exemple.fr, aide au 01 42 00 00 00 ou au 39 89"
    assert nettoyer(texte) == texte
