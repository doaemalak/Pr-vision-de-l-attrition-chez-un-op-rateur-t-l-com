// Adresse et cle de l'API, lues dans app_mobile/.env (fichier jamais versionne, comme le .env de l'API) :
//   EXPO_PUBLIC_API_URL=http://localhost:8000      navigateur du poste (npx expo start --web)
//   EXPO_PUBLIC_API_URL=http://10.0.2.2:8000       emulateur Android
//   EXPO_PUBLIC_API_URL=http://IP_DU_POSTE:8000    telephone sur le meme wifi (Expo Go)
//   EXPO_PUBLIC_API_KEY=...                        identique a API_KEY du .env de l'API
// Redemarrer « npx expo start » apres toute modification du .env.
export const API = {
  url: process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000',
  cle: process.env.EXPO_PUBLIC_API_KEY ?? '',
};

// Champs que le conseiller ne saisit pas : valeurs les plus frequentes du jeu de donnees.
// Ils restent modifiables ici ; l'API exige les 19 variables du modele.
export const VALEURS_PAR_DEFAUT = {
  gender: 'Female', SeniorCitizen: 0, Partner: 'No', Dependents: 'No',
  PhoneService: 'Yes', MultipleLines: 'No', OnlineBackup: 'No', DeviceProtection: 'No',
  StreamingTV: 'No', StreamingMovies: 'No', PaperlessBilling: 'Yes',
};
