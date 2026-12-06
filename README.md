# 🤖 A.Y.L.A. — Assistant personnel pour Windows

**A.Y.L.A.** (*Artificial Your Life Assistant*) est un assistant personnel qui
vit sur ton PC Windows. Tu lui parles à l'écrit ou à la voix (« Wake up Ayla »),
et elle t'aide au quotidien : briefing du matin (météo, agenda, mails,
actualités), rappels, mails Gmail et Google Agenda, lecture de documents (PDF,
Word, Excel, images), lecture de l'écran, recherche sur le web, pilotage de la
TV et de la box. Disponible en 5 langues (français, anglais, turc, espagnol,
allemand). Gratuite, sans compte, sans publicité : tes réglages et ta mémoire
restent sur ton PC.

⬇️ **Télécharger** : [dernière version (Ayla-Setup.exe)](https://github.com/BonkorAccessories/Ayla-app/releases/latest)

---

## 📸 Aperçu

<p align="center"><img src="captures/1-accueil.png" alt="Écran d'accueil d'Ayla : logo, salutation et quatre suggestions (briefing, mails, agenda, rappels), barre de saisie avec trombone et micro" width="720"></p>

<table>
  <tr>
    <td align="center"><img src="captures/2-bienvenue.png" alt="Écran de Bienvenue, étape IA : cartes Gemini et Groq où coller une clé gratuite" width="360"><br><b>La Bienvenue en 5 étapes</b></td>
    <td align="center"><img src="captures/3-voix.png" alt="Paramètres Voix : son, volume, réponse à voix haute, écoute « Wake up Ayla », choix de la voix" width="360"><br><b>La voix</b></td>
  </tr>
  <tr>
    <td align="center"><img src="captures/4-comptes-google.png" alt="Paramètres Comptes : bouton Importer le fichier Google et guide en 8 étapes" width="360"><br><b>Gmail et Agenda</b></td>
    <td align="center"><img src="captures/5-confidentialite.png" alt="Paramètres Confidentialité : interrupteurs Micro, Caméra (coupée) et Lecture de l'écran" width="360"><br><b>La confidentialité</b></td>
  </tr>
</table>

---

## ✨ Ce qu'Ayla sait faire

- **Parler et écouter** : réponse écrite ou à voix haute, voix naturelle
  (Kokoro, sur le PC), réveil mains libres par « Wake up Ayla » (à activer dans Paramètres > Voix).
- **Briefing** : « fais-moi mon briefing » → météo, agenda du jour, rappels,
  mails non lus et titres de l'actualité, en cartes.
- **Rappels** uniques ou récurrents (« rappelle-moi tous les lundis à 8 h... »).
- **Mails et agenda** (Gmail, Google Agenda, facultatif) : lire, trier,
  répondre, ajouter un rendez-vous.
- **Documents** : résumer ou répondre sur un PDF (même scanné), un fichier Word,
  Excel, CSV ou une image.
- **Écran et caméra** : lire le texte de l'écran, décrire une image (toujours
  après ton accord).
- **Maison** : piloter la box Android TV et certaines TV (volume, chaînes,
  pause...).
- **Mémoire** : Ayla retient ce que tu lui demandes de retenir (tes
  préférences, tes proches...), et tu peux tout voir et effacer.

## 🛡️ Toi d'abord

- **Rien ne se fait sans toi** : envoyer un mail, supprimer quelque chose,
  ouvrir un fichier, lire l'écran... Ayla affiche une carte et attend que tu
  cliques « Confirmer ». Un mail ou une page piégés ne peuvent pas la faire agir
  à ta place.
- **Tes clés d'IA sont chiffrées** par Windows, sur ton PC, et ne sont jamais
  réaffichées.
- **Micro, caméra, lecture de l'écran** : chacun a son interrupteur. La caméra
  est coupée au départ.
- À savoir : pour te répondre, ton message part chez le service d'IA que tu
  choisis (Gemini, Groq...). Avec **Ollama** (IA installée sur ton PC), rien ne
  sort du PC.

---

## 💻 Installer Ayla

**Il faut** : Windows 10 (version 1809 ou plus récente) ou Windows 11, en 64 bits, et une connexion internet pour l'IA.

1. Télécharge **Ayla-Setup.exe** dans la [dernière version](https://github.com/BonkorAccessories/Ayla-app/releases/latest).
2. Double-clique dessus. Pas besoin d'être administrateur.
3. **Windows peut afficher « Windows a protégé votre ordinateur »** : c'est
   normal pour un petit programme qui n'est pas encore « signé » (un certificat
   payant). Clique **Informations complémentaires**, puis **Exécuter quand même**.
4. Suis l'installation, puis ouvre Ayla.

<details>
<summary>Vérifier que le fichier n'a pas été modifié (facultatif)</summary>

Chaque version donne l'**empreinte SHA-256** de Ayla-Setup.exe. Dans un terminal
PowerShell, dans le dossier du téléchargement :

```
Get-FileHash .\Ayla-Setup.exe -Algorithm SHA256
```

Le résultat doit être exactement celui écrit sous la version.
</details>

## 🚀 Premier lancement

Un écran de **Bienvenue** te guide en 5 étapes (tout se change plus tard dans
les Paramètres) :

1. **Langue**.
2. **IA** : Ayla a besoin d'une IA pour te répondre. Le plus simple est une clé
   **gratuite** :
   - **Gemini** : [aistudio.google.com/apikey](https://aistudio.google.com/apikey) → « Create API key » ;
   - ou **Groq** : [console.groq.com/keys](https://console.groq.com/keys) → « Create API Key ».

   Colle la clé dans sa carte, clique **Enregistrer** puis **Tester**.
   *Un abonnement ChatGPT Plus ou Claude Pro ne donne pas de clé : il faut une clé « API ».*
3. **Voix** : clique **Télécharger** pour la voix naturelle (environ 350 Mo, une
   seule fois). Sans elle, Ayla utilise la voix de Windows.
   *La voix naturelle parle français, anglais et espagnol. En turc et en
   allemand, Ayla prend la voix Windows de la langue si elle est installée
   (Paramètres de Windows > Heure et langue > Voix), sinon la voix Google (en
   ligne).*
4. **Comptes Google** (facultatif) : voir plus bas.
5. **Maison** (facultatif) : Ayla cherche la TV et la box sur ton wifi.

<details>
<summary>🖥️ IA sur ton PC avec Ollama (facultatif, sans clé, sans internet)</summary>

1. Installe Ollama depuis [ollama.com](https://ollama.com).
2. Dans un terminal : `ollama pull qwen3:4b` (un petit modèle qui sait utiliser
   les outils d'Ayla).
3. Dans Ayla : **Paramètres > IA**, choisis le modèle dans la carte Ollama.

Ayla l'utilise quand les IA en ligne ne répondent pas. Il faut un PC assez
puissant : c'est plus lent qu'une IA en ligne.
</details>

## 📧 Connecter Gmail et Google Agenda (facultatif)

Ayla marche très bien sans. Pour les mails et l'agenda, chaque personne crée
**son propre accès Google** (gratuit, environ 15 minutes, une seule fois) : tes
mails ne passent ainsi par le projet de personne d'autre.

1. Ouvre [console.cloud.google.com](https://console.cloud.google.com) avec ton
   compte Google et crée un projet (nom : Ayla).
2. Menu **API et services > Bibliothèque** : active **Gmail API** et
   **Google Calendar API**.
3. Menu **Google Auth Platform > Branding** (ou **Commencer**) : nom Ayla, ton
   adresse mail, type **Externe**, puis **Créer**.
4. Dans **Audience**, clique **Publier l'application** (sinon la connexion
   expire tous les 7 jours).
5. **Clients > Créer un client**, type **Application de bureau**.
6. Télécharge le fichier JSON, puis dans Ayla : **Paramètres > Comptes >
   Importer le fichier Google**.
7. Ajoute un compte, coche **Mail** et/ou **Calendrier**, puis **Authentifier**.
   Google dira « application non validée » : c'est normal, c'est ta propre
   application. Clique **Paramètres avancés** puis **Accéder à Ayla**.
8. **« Erreur 403 : access_denied »** ? Publie l'application (étape 4), ou ajoute
   ton adresse Gmail complète dans **Audience > Utilisateurs tests**.

Le même guide est dans Ayla (Paramètres > Comptes > « Comment obtenir ce fichier ? »).

---

## 🔄 Mises à jour

Une fois par jour, Ayla regarde ici s'il existe une nouvelle version et te
prévient. Rien ne s'installe tout seul : télécharge le nouvel Ayla-Setup.exe et
lance-le, il s'installe par-dessus en gardant tes réglages. Pour couper la
vérification : **Paramètres > Général > Vérifier les mises à jour**.

## 🗑️ Désinstaller

**Paramètres de Windows > Applications > A.Y.L.A. > Désinstaller.** Ayla demande
si tu veux aussi effacer tes données (réglages, mémoire, comptes, voix).
Si tu avais connecté Google, retire aussi l'accès dans ton compte Google :
[myaccount.google.com/connections](https://myaccount.google.com/connections).

---

## 📜 Licences

- **A.Y.L.A.** est gratuite. Son code n'est pas publié.
- **Ayla-voix**, le lecteur vocal (un programme à part, lancé par Ayla), est
  sous licence **GNU GPL v3 ou ultérieure** : son code source est dans le
  dossier [`ayla-voix/`](ayla-voix/), et il est aussi installé avec Ayla.
- Les logiciels et modèles utilisés par Ayla et leurs licences sont listés dans
  [`LICENCES-TIERS.txt`](LICENCES-TIERS.txt).

## 🐞 Un problème ?

Ouvre un [ticket](https://github.com/BonkorAccessories/Ayla-app/issues) en
décrivant ce que tu faisais. Le journal des erreurs se trouve dans
`%LOCALAPPDATA%\Ayla\journaux\ayla.log` : relis-le avant de le joindre.
