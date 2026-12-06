import NetInfo from '@react-native-community/netinfo';
import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { API, VALEURS_PAR_DEFAUT } from './src/config';
import { envoyerFileAttente, evaluer, resultatsEnCache, tailleFileAttente } from './src/service';

const CHOIX = {
  Contract: [['Month-to-month', 'Mensuel'], ['One year', '1 an'], ['Two year', '2 ans']],
  InternetService: [['Fiber optic', 'Fibre'], ['DSL', 'ADSL'], ['No', 'Aucun']],
  PaymentMethod: [['Electronic check', 'Chèque élec.'], ['Mailed check', 'Chèque'],
    ['Bank transfer (automatic)', 'Virement'], ['Credit card (automatic)', 'Carte']],
  TechSupport: [['No', 'Non'], ['Yes', 'Oui']],
  OnlineSecurity: [['No', 'Non'], ['Yes', 'Oui']],
};
const LIBELLES = { Contract: 'Contrat', InternetService: 'Internet', PaymentMethod: 'Paiement',
  TechSupport: 'Support technique', OnlineSecurity: 'Sécurité en ligne' };
const COULEURS = { faible: '#D6F1EA', moyen: '#FDF0DC', 'élevé': '#FDE2DF' };

export default function App() {
  const [nom, setNom] = useState('');            // repere local du conseiller, jamais envoye a l'API
  const [nombres, setNombres] = useState({ tenure: '2', MonthlyCharges: '70', TotalCharges: '140' });
  const [choix, setChoix] = useState({ Contract: 'Month-to-month', InternetService: 'Fiber optic',
    PaymentMethod: 'Electronic check', TechSupport: 'No', OnlineSecurity: 'No' });
  const [enLigne, setEnLigne] = useState(true);
  const [enCours, setEnCours] = useState(false);
  const [resultat, setResultat] = useState(null);
  const [message, setMessage] = useState(null);
  const [erreur, setErreur] = useState(null);
  const [cache, setCache] = useState([]);
  const [attente, setAttente] = useState(0);

  const rafraichir = useCallback(async () => {
    setCache(await resultatsEnCache());
    setAttente(await tailleFileAttente());
  }, []);

  useEffect(() => {
    rafraichir();
    return NetInfo.addEventListener(async (etat) => {
      const connecte = Boolean(etat.isConnected);
      setEnLigne(connecte);
      if (connecte) {                             // retour du reseau : on vide la file d'attente
        const n = await envoyerFileAttente(API);
        if (n > 0) setMessage(`${n} demande(s) en attente envoyée(s).`);
        rafraichir();
      }
    });
  }, [rafraichir]);

  async function lancer() {
    setEnCours(true); setResultat(null); setErreur(null); setMessage(null);
    const client = {
      ...VALEURS_PAR_DEFAUT, ...choix,
      tenure: parseInt(nombres.tenure, 10), MonthlyCharges: Number(nombres.MonthlyCharges),
      TotalCharges: Number(nombres.TotalCharges),
      InternetService: choix.InternetService,
      TechSupport: choix.InternetService === 'No' ? 'No internet service' : choix.TechSupport,
      OnlineSecurity: choix.InternetService === 'No' ? 'No internet service' : choix.OnlineSecurity,
    };
    if (choix.InternetService === 'No') {
      for (const c of ['OnlineBackup', 'DeviceProtection', 'StreamingTV', 'StreamingMovies']) {
        client[c] = 'No internet service';
      }
    }
    if ([client.tenure, client.MonthlyCharges, client.TotalCharges].some((v) => Number.isNaN(v) || v < 0)) {
      setErreur('Saisissez des nombres positifs.'); setEnCours(false); return;
    }
    try {
      const r = await evaluer(API, nom || 'Client sans nom', client);
      if (r.enAttente) setMessage(`Hors ligne : demande mise en attente, envoi au retour du réseau. (${r.message})`);
      else {
        setResultat(r.resultat);
        // le service repond de nouveau : on vide aussi la file (cas d'une API arretee sans coupure reseau)
        const n = await envoyerFileAttente(API);
        if (n > 0) setMessage(`${n} demande(s) en attente envoyée(s).`);
      }
    } catch (e) {
      setErreur(e.message);
    } finally {
      setEnCours(false);
      rafraichir();
    }
  }

  return (
    <View style={s.ecran}>
      <Text style={s.titre}>Risque de départ client</Text>
      {!enLigne && <Text style={s.horsLigne}>Hors ligne · derniers résultats affichés depuis le téléphone</Text>}
      <ScrollView contentContainerStyle={s.corps}>
        <Text style={s.libelle}>Repère du client (reste sur le téléphone)</Text>
        <TextInput style={s.saisie} value={nom} onChangeText={setNom} placeholder="ex. M. Alaoui, agence centre" />
        {[['tenure', 'Ancienneté (mois)'], ['MonthlyCharges', 'Facture mensuelle ($)'],
          ['TotalCharges', 'Total facturé ($)']].map(([c, l]) => (
          <View key={c}>
            <Text style={s.libelle}>{l}</Text>
            <TextInput style={s.saisie} keyboardType="numeric" value={nombres[c]}
              onChangeText={(v) => setNombres({ ...nombres, [c]: v })} />
          </View>
        ))}
        {Object.entries(CHOIX).map(([c, options]) => (
          <View key={c}>
            <Text style={s.libelle}>{LIBELLES[c]}</Text>
            <View style={s.ligne}>
              {options.map(([valeur, texte]) => (
                <Pressable key={valeur} onPress={() => setChoix({ ...choix, [c]: valeur })}
                  style={[s.option, choix[c] === valeur && s.optionActive]}>
                  <Text style={choix[c] === valeur ? s.texteActif : null}>{texte}</Text>
                </Pressable>
              ))}
            </View>
          </View>
        ))}
        <Pressable style={[s.bouton, enCours && s.inactif]} disabled={enCours} onPress={lancer}>
          {enCours ? <ActivityIndicator color="#fff" /> : <Text style={s.texteBouton}>Évaluer le risque</Text>}
        </Pressable>

        {resultat && (
          <View style={[s.carte, { backgroundColor: COULEURS[resultat.niveau] }]}>
            <Text style={s.verdict}>Risque {resultat.niveau} ({resultat.fourchette})</Text>
            {resultat.facteurs.map((f) => <Text key={f.variable}>• {f.phrase}</Text>)}
            <Text style={s.conseil}>
              {resultat.niveau === 'élevé' ? "Proposer une offre de fidélisation (ex. passage à un contrat d'un an)."
                : resultat.niveau === 'moyen' ? 'Faire un point sur la satisfaction du client.'
                  : 'Aucune action particulière.'}
            </Text>
            <Text style={s.petit}>modèle v{resultat.version_modele} · réf. {resultat.id_requete}</Text>
          </View>
        )}
        {message && <View style={[s.carte, s.info]}><Text>{message}</Text></View>}
        {erreur && <View style={[s.carte, s.rouge]}><Text style={s.verdict}>{erreur}</Text></View>}

        <Text style={s.sousTitre}>Derniers résultats {attente > 0 ? `· ${attente} en attente d'envoi` : ''}</Text>
        {cache.length === 0 && <Text style={s.petit}>Aucun résultat enregistré.</Text>}
        {cache.map((c) => (
          <View key={c.date} style={[s.carte, s.petiteCarte]}>
            <Text style={{ fontWeight: 'bold' }}>{c.nom} · risque {c.resultat.niveau}</Text>
            <Text style={s.petit}>{new Date(c.date).toLocaleString('fr-FR')} · modèle v{c.resultat.version_modele}</Text>
          </View>
        ))}
        <Text style={s.petit}>Aide à la décision : le conseiller reste seul juge de l'offre proposée.</Text>
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  ecran: { flex: 1, backgroundColor: '#F2F5FB' },
  titre: { backgroundColor: '#1F3A5F', color: '#fff', fontSize: 20, fontWeight: 'bold',
    paddingTop: 54, paddingBottom: 14, paddingHorizontal: 20 },
  horsLigne: { backgroundColor: '#E67E22', color: '#fff', padding: 8, textAlign: 'center', fontWeight: 'bold' },
  corps: { padding: 20, paddingBottom: 60 },
  libelle: { fontWeight: 'bold', color: '#22304F', marginTop: 12, marginBottom: 4 },
  saisie: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#C9D4EC', borderRadius: 6, padding: 10,
    fontSize: 17 },
  ligne: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  option: { borderWidth: 1, borderColor: '#C9D4EC', borderRadius: 18, paddingVertical: 8, paddingHorizontal: 14,
    backgroundColor: '#fff' },
  optionActive: { backgroundColor: '#2E7D9A', borderColor: '#2E7D9A' },
  texteActif: { color: '#fff', fontWeight: 'bold' },
  bouton: { backgroundColor: '#2E7D9A', borderRadius: 8, padding: 15, alignItems: 'center', marginTop: 22 },
  inactif: { backgroundColor: '#8FBFCF' },
  texteBouton: { color: '#fff', fontSize: 17, fontWeight: 'bold' },
  carte: { marginTop: 16, padding: 14, borderRadius: 8 },
  petiteCarte: { backgroundColor: '#fff', marginTop: 8, padding: 10 },
  info: { backgroundColor: '#EAF2F7' },
  rouge: { backgroundColor: '#FDF1F0' },
  verdict: { fontWeight: 'bold', fontSize: 18, marginBottom: 6, color: '#22304F' },
  conseil: { marginTop: 8, fontStyle: 'italic' },
  sousTitre: { fontWeight: 'bold', fontSize: 16, marginTop: 26, color: '#1F3A5F' },
  petit: { color: '#6B7791', marginTop: 4, fontSize: 13 },
});
