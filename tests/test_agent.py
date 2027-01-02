import pytest

from agent_esgi.agent import REFUS, SOCLE, Agent
from agent_esgi.documents import Chunk
from agent_esgi.garde_fou import GardeFou
from agent_esgi.reglages import Reglages
from agent_esgi.texte import elargir, tokeniser

CHUNKS = [
    Chunk("bibliotheque", 1, "La bibliothèque ouvre à 8 heures et ferme à 20 heures."),
    Chunk("stage", 2, "La convention de stage doit être signée avant le départ."),
    Chunk("rag", 3, "Chunking splits a document into smaller parts."),
    Chunk("examen", 4, "Le partiel de statistiques dure deux heures."),
]


class FauxLLM:
    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.appels = []

    def repondre(self, messages):
        self.appels.append(messages)
        return self.reponses.pop(0)


def test_bm25_ignore_les_accents_et_le_pluriel():
    passages = Agent(CHUNKS).chercher("conventions de stages signees")
    assert passages[0].source == "stage"


def test_tokeniser_garde_les_racines_utiles():
    assert tokeniser("Les absences") == tokeniser("absence")
    assert tokeniser("le la les de") == []


def test_le_glossaire_relie_les_mots_des_etudiants_a_ceux_de_l_ecole():
    assert "fraude" in elargir("Et si je triche ?")


def test_reponse_avec_sources():
    llm = FauxLLM("Elle ouvre à 8 heures [1].")
    reponse = Agent(CHUNKS, llm).repondre("À quelle heure ouvre la bibliothèque ?")
    assert reponse.sources[0].source == "bibliotheque"
    assert "ouvre à 8 heures" in llm.appels[0][1]["content"]


def test_hors_sujet_refuse_sans_appeler_le_llm():
    llm = FauxLLM()
    reponse = Agent(CHUNKS, llm).repondre("Recette de tajine aux pruneaux")
    assert reponse.refus and reponse.texte == REFUS and not llm.appels


def test_refus_du_llm_sans_sources():
    reponse = Agent(CHUNKS, FauxLLM(REFUS)).repondre("Qui signe la convention de stage ?")
    assert reponse.refus and not reponse.sources


def test_question_de_suivi_reformulee():
    llm = FauxLLM("À quelle heure ferme la bibliothèque ?", "À 20 heures [1].")
    historique = [{"role": "user", "content": "À quelle heure ouvre la bibliothèque ?"}]
    reponse = Agent(CHUNKS, llm).repondre("Et elle ferme quand ?", historique)
    assert reponse.sources[0].source == "bibliotheque"


def test_sans_document():
    with pytest.raises(ValueError):
        Agent([])


def test_le_garde_fou_connait_les_mots_des_etudiants():
    chunks = [*CHUNKS, Chunk("reglement", 5, "Toute fraude est sanctionnée.")]
    assert not Agent(chunks).repondre("Et si je triche ?").refus


def test_couverture_entre_0_et_1():
    garde_fou = GardeFou(CHUNKS)
    assert garde_fou.couverture("recette de tajine", CHUNKS) == 0
    assert garde_fou.couverture("convention de stage", CHUNKS) == 1


def test_un_reglage_change_la_recherche():
    chunks = [*CHUNKS, Chunk("reglement", 5, "Toute fraude est sanctionnée.")]
    agent = Agent(chunks, reglages=Reglages(glossaire=False, nb_passages=2))
    assert len(agent.chercher("triche")) == 2
    assert agent.repondre("Et si je triche ?").refus


def test_citations_remises_au_format_simple():
    llm = FauxLLM("Elle ouvre à 8 heures【1†L1-L2】.")
    reponse = Agent(CHUNKS, llm).repondre("À quelle heure ouvre la bibliothèque ?")
    assert reponse.texte == "Elle ouvre à 8 heures [1]."


def test_le_socle_est_envoye_et_contient_la_phrase_de_refus():
    llm = FauxLLM("Elle ouvre à 8 heures [1].")
    Agent(CHUNKS, llm).repondre("À quelle heure ouvre la bibliothèque ?")
    socle = SOCLE.read_text(encoding="utf-8")
    assert llm.appels[0][0] == {"role": "system", "content": socle}
    assert REFUS in socle
