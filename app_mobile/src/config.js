// Adresse et cle de l'API : le seul fichier qui change selon l'endroit ou tourne l'application.
//   navigateur du poste (npm run web) : http://localhost:8000
//   emulateur Android                 : http://10.0.2.2:8000
//   telephone sur le meme wifi        : http://IP_DU_POSTE:8000
// La cle doit etre identique a API_KEY du fichier .env de l'API.
export const API = { url: 'http://localhost:8000', cle: 'changez-moi-cle-secrete' };

// Champs que le conseiller ne saisit pas : valeurs les plus frequentes du jeu de donnees.
// Ils restent modifiables ici ; l'API exige les 19 variables du modele.
export const VALEURS_PAR_DEFAUT = {
  gender: 'Female', SeniorCitizen: 0, Partner: 'No', Dependents: 'No',
  PhoneService: 'Yes', MultipleLines: 'No', OnlineBackup: 'No', DeviceProtection: 'No',
  StreamingTV: 'No', StreamingMovies: 'No', PaperlessBilling: 'Yes',
};
