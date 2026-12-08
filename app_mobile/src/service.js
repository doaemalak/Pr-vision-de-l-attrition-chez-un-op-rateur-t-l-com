// Couche service : appels a l'API + mode hors ligne (cache des resultats et file d'attente).
import AsyncStorage from '@react-native-async-storage/async-storage';

export class ErreurService extends Error {}
export class HorsLigne extends Error {}

const CLE_CACHE = 'resultats';      // derniers resultats consultes (affiches meme sans reseau)
const CLE_FILE = 'file_attente';    // demandes faites hors ligne, envoyees au retour du reseau
const TAILLE_CACHE = 20;

const MESSAGES = {
  401: 'Application non autorisee.',
  422: 'Donnees saisies invalides.',
  429: 'Trop de demandes, patientez une minute.',
};

async function lire(cle) {
  return JSON.parse((await AsyncStorage.getItem(cle)) ?? '[]');
}

async function ecrire(cle, valeur) {
  await AsyncStorage.setItem(cle, JSON.stringify(valeur));
}

export async function appelerExplain(api, client, delaiMs = 8000) {
  const controle = new AbortController();
  const minuteur = setTimeout(() => controle.abort(), delaiMs);
  let r;
  try {
    r = await fetch(`${api.url}/v1/explain`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-API-Key': api.cle },
      body: JSON.stringify(client),
      signal: controle.signal,
    });
  } catch (e) {
    throw new HorsLigne(e.name === 'AbortError' ? 'Le service ne repond pas.' : 'Pas de connexion au service.');
  } finally {
    clearTimeout(minuteur);
  }
  if (r.ok) return r.json(); // { niveau, fourchette, facteurs, version_modele, id_requete, ... }
  throw new ErreurService(MESSAGES[r.status] ?? `Erreur du service (${r.status}).`);
}

async function memoriser(nom, client, resultat) {
  const cache = await lire(CLE_CACHE);
  cache.unshift({ nom, client, resultat, date: new Date().toISOString() });
  await ecrire(CLE_CACHE, cache.slice(0, TAILLE_CACHE));
}

// En ligne : resultat + mise en cache. Hors ligne : la demande part en file d'attente.
export async function evaluer(api, nom, client) {
  try {
    const resultat = await appelerExplain(api, client);
    await memoriser(nom, client, resultat);
    return { resultat };
  } catch (e) {
    if (!(e instanceof HorsLigne)) throw e;
    const file = await lire(CLE_FILE);
    file.push({ nom, client, date: new Date().toISOString() });
    await ecrire(CLE_FILE, file);
    return { enAttente: true, message: e.message };
  }
}

// Appelee au retour du reseau : envoie les demandes en attente, garde celles qui echouent encore.
// Un seul envoi a la fois : le retour du reseau peut declencher plusieurs evenements tres rapproches,
// et deux envois simultanes liraient la meme file et enverraient chaque demande deux fois.
let envoiEnCours = null;

export function envoyerFileAttente(api) {
  if (envoiEnCours) return envoiEnCours.then(() => 0);
  envoiEnCours = viderFile(api).finally(() => { envoiEnCours = null; });
  return envoiEnCours;
}

async function viderFile(api) {
  const file = await lire(CLE_FILE);
  const restantes = [];
  let envoyees = 0;
  for (const demande of file) {
    try {
      await memoriser(demande.nom, demande.client, await appelerExplain(api, demande.client));
      envoyees += 1;
    } catch {
      restantes.push(demande);
    }
  }
  await ecrire(CLE_FILE, restantes);
  return envoyees;
}

export const resultatsEnCache = () => lire(CLE_CACHE);
export const tailleFileAttente = async () => (await lire(CLE_FILE)).length;
