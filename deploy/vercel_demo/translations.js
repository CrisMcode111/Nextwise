'use strict';
// Interface copy only. Project text, model output and source quotations are never translated here.
(() => {
  const resources={
    en:{language:'Language',checking:'Checking beta access…',prompt:'Explore the synthetic demo or sign in to check beta access.',
      demo:'Explore demo',join:'Join the beta / Sign in',signin:'Sign in with Google',signinUnavailable:'Sign-in is unavailable. Please try again later.',
      waiting:'You are on the beta waiting list. Sign in again to check for an available place.',denied:'This account does not currently have beta access.',
      check:'Check again',signout:'Sign out',delete:'Delete this local workspace',
      exportLocal:'Download local workspace',exportConfirm:'This file contains your private workspace. Store it securely. Continue?',exportError:'The local workspace could not be downloaded. Reload to try again.',
      local:'Your workspace is stored in this browser profile and is not encrypted or synchronized across devices.',
      legacy:'Earlier workspace data exists in this browser. Import it into this account only if it belongs to you. The original data will be preserved.',
      import:'Import earlier workspace',fresh:'Start a new workspace',storage:'Browser storage is unavailable. Your workspace was not opened.',
      demoNotice:'Synthetic demonstration: the project and opportunity below are invented examples, not research or recommendations.',
      demoUnderstanding:'Project understanding',demoProject:'A fictional neighbourhood library wants to make its free community workshops easier to discover and organize.',
      demoTitle:'Example: explore a workshop planning assistant',demoSummary:'An illustrative opportunity to examine how a planning assistant might help staff organize workshop information.',
      demoDetails:'View example analysis',demoExplanation:'This example has no source evidence. Feasibility, cost and benefits are unknown; a real discovery would require independent research.',
      demoNone:'No demo decision yet.',remember:'Remember',explore:'Explore',dismiss:'Dismiss',undo:'Undo dismissal',back:'Back to beta access',
      demoRemembered:'Remembered in this demonstration.',demoExplored:'Marked for exploration in this demonstration.',demoDismissed:'Dismissed in this demonstration.',demoUndone:'Dismissal undone in this demonstration.',
      sessionChanged:'The session changed in another tab. Reload to continue.',workspaceError:'The workspace could not be loaded.',
      logoutError:'Sign-out could not be confirmed. This workspace remains hidden; please retry.',retryLogout:'Retry sign out',
      deleteConfirm:'Delete this account’s workspace from this browser?',deleteError:'The local workspace could not be deleted.',
      importError:'Browser storage is unavailable; the earlier data was left intact.'},
    fr:{language:'Langue',checking:'Vérification de l’accès bêta…',prompt:'Explorez la démonstration fictive ou connectez-vous pour vérifier votre accès.',
      demo:'Explorer la démo',join:'Rejoindre la bêta / Se connecter',signin:'Se connecter avec Google',signinUnavailable:'La connexion est indisponible. Réessayez plus tard.',
      waiting:'Vous êtes sur la liste d’attente. Reconnectez-vous pour vérifier si une place est disponible.',denied:'Ce compte n’a pas actuellement accès à la bêta.',
      check:'Vérifier à nouveau',signout:'Se déconnecter',delete:'Supprimer cet espace local',
      exportLocal:'Télécharger l’espace local',exportConfirm:'Ce fichier contient votre espace privé. Conservez-le en lieu sûr. Continuer ?',exportError:'Impossible de télécharger l’espace local. Rechargez la page pour réessayer.',
      local:'Votre espace est stocké dans ce profil de navigateur. Il n’est ni chiffré ni synchronisé entre appareils.',
      legacy:'Des données antérieures existent dans ce navigateur. Importez-les dans ce compte uniquement si elles vous appartiennent. Les données d’origine seront conservées.',
      import:'Importer l’espace antérieur',fresh:'Créer un nouvel espace',storage:'Le stockage du navigateur est indisponible. Votre espace n’a pas été ouvert.',
      demoNotice:'Démonstration fictive : le projet et la piste ci-dessous sont inventés, sans recherche ni recommandation réelle.',
      demoUnderstanding:'Compréhension du projet',demoProject:'Une bibliothèque de quartier fictive souhaite faciliter la découverte et l’organisation de ses ateliers gratuits.',
      demoTitle:'Exemple : explorer un assistant de planification d’ateliers',demoSummary:'Une piste illustrative pour examiner comment un assistant pourrait aider à organiser les informations sur les ateliers.',
      demoDetails:'Voir l’analyse d’exemple',demoExplanation:'Cet exemple ne comporte aucune source. La faisabilité, le coût et les bénéfices sont inconnus ; une recherche réelle serait nécessaire.',
      demoNone:'Aucune décision dans la démo.',remember:'Mémoriser',explore:'Explorer',dismiss:'Écarter',undo:'Annuler le rejet',back:'Retour à l’accès bêta',
      demoRemembered:'Mémorisé dans cette démonstration.',demoExplored:'À explorer dans cette démonstration.',demoDismissed:'Écarté dans cette démonstration.',demoUndone:'Rejet annulé dans cette démonstration.',
      sessionChanged:'La session a changé dans un autre onglet. Rechargez la page pour continuer.',workspaceError:'Impossible de charger l’espace de travail.',
      logoutError:'La déconnexion n’a pas pu être confirmée. L’espace reste masqué ; réessayez.',retryLogout:'Réessayer la déconnexion',
      deleteConfirm:'Supprimer l’espace de ce compte dans ce navigateur ?',deleteError:'Impossible de supprimer l’espace local.',
      importError:'Le stockage est indisponible ; les données antérieures sont conservées.'}
  };
  let language='en';
  try{const saved=localStorage.getItem('nextwise.language');language=['en','fr'].includes(saved)?saved:(navigator.language||'').toLowerCase().startsWith('fr')?'fr':'en';}
  catch(_){language=(navigator.language||'').toLowerCase().startsWith('fr')?'fr':'en';}
  window.NEXTWISE_LANGUAGE=language;document.documentElement.lang=language;
  const workspaceFr={
    'Discovering opportunities…':'Recherche de pistes…',
    'First discovered: ':'Première découverte : ',
    'Current assessment rediscovered: ':'Évaluation actuelle redécouverte : ',
    'Publication date reported by search provider: ':'Date de publication indiquée par le fournisseur de recherche : ',
    ' (not independently verified).':' (non vérifiée indépendamment).',
    'Saved & exploring (':'Enregistrées et en cours d’exploration (',
    'Remembered: ':'Mémorisées : ',' · Exploring: ':' · En cours d’exploration : ',
    'Dismissed opportunities (':'Pistes écartées (',
    'Earlier unassigned history (':'Historique antérieur non attribué (',
    'This browser workspace holds up to ':'Cet espace de navigateur peut contenir au maximum ',
    ' projects.':' projets.',
    ' Reference: ':' Référence : ',
    'Browser storage is unavailable. Existing data has been left intact; changes cannot be saved.':'Le stockage du navigateur est indisponible. Les données existantes sont conservées ; les modifications ne peuvent pas être enregistrées.',
    'Saved workspace could not be read. Existing browser data has been left intact; changes cannot be saved.':'Impossible de lire l’espace enregistré. Les données existantes sont conservées ; les modifications ne peuvent pas être enregistrées.',
    'Browser storage is unavailable. This change was not saved.':'Le stockage du navigateur est indisponible. Cette modification n’a pas été enregistrée.',
    'Browser storage is full or unavailable. This change was not saved; your existing workspace is unchanged.':'Le stockage du navigateur est plein ou indisponible. Cette modification n’a pas été enregistrée ; votre espace existant reste inchangé.',
    'Sending feedback…':'Envoi de l’avis…',
    'Please do not include confidential project information in feedback.':'Veuillez ne pas inclure d’informations confidentielles sur votre projet dans votre avis.',
    'Rate any dimension from 1 to 5, or skip it. Please do not include confidential information.':'Évaluez chaque dimension de 1 à 5 ou ignorez-la. Veuillez ne pas inclure d’informations confidentielles.',
    'Remembered · Exploring':'Mémorisée · En cours d’exploration',
    'An earlier decision was preserved, but the original recommendation and evidence are not available.':'Une décision antérieure a été conservée, mais la recommandation et ses sources ne sont plus disponibles.',
    'Recent development (source claim; not independently verified)':'Développement récent (selon la source ; non vérifié indépendamment)',
    'Established opportunity':'Piste établie','Novelty not established':'Nouveauté non établie',
    'Use the existing evidence and next action above to investigate. Notes stay in this browser.':'Utilisez les sources et la prochaine action ci-dessus pour votre investigation. Les notes restent dans ce navigateur.',
    'No separate prerequisites were supplied. Review feasibility and integration effort above.':'Aucun prérequis distinct n’a été fourni. Examinez la faisabilité et l’effort d’intégration ci-dessus.',
    'Dismissed. You can undo this in Dismissed opportunities.':'Piste écartée. Vous pouvez annuler ce choix dans les pistes écartées.',
    'Answer the questions above, then select Discover to continue this discovery. The continuation expires after 30 minutes.':'Répondez aux questions ci-dessus, puis choisissez Découvrir pour poursuivre cette recherche. La possibilité de poursuivre expire après 30 minutes.',
    'Discovery reflects the information available at the time of research. Results may differ when a new discovery is performed.':'La recherche reflète les informations disponibles au moment de son exécution. Les résultats peuvent varier lors d’une nouvelle recherche.',
    'No supported opportunities found in this discovery.':'Aucune piste étayée trouvée dans cette recherche.',
    'Your latest discovery results will appear here.':'Les résultats de votre dernière recherche apparaîtront ici.',
    'These older decisions could not be reliably associated with a project. Their original details are unavailable.':'Ces anciennes décisions n’ont pas pu être associées de façon fiable à un projet. Leurs détails d’origine ne sont pas disponibles.',
    'Reading public repository…':'Lecture du dépôt public…',
    'The project or history changed. Start a new discovery instead of continuing this one.':'Le projet ou son historique a changé. Lancez une nouvelle recherche au lieu de poursuivre celle-ci.',
    'Discovery returned an invalid result.':'La recherche a renvoyé un résultat invalide.',
    'Discovery returned an invalid completion time.':'La recherche a renvoyé une date de fin invalide.',
    'Discovery returned an invalid opportunity.':'La recherche a renvoyé une piste invalide.',
    ' Previous successful discovery results remain visible.':' Les résultats de la dernière recherche réussie restent visibles.',
    'Untitled project':'Projet sans titre','Source':'Source','Original source':'Source originale',
    'Dismissed':'Écartée','Exploring':'En cours d’exploration','Remembered':'Mémorisée','Active':'Active',
    'What it could improve':'Ce que cette piste pourrait améliorer','How':'Comment',
    'View full analysis':'Voir l’analyse complète','First discovery time unavailable.':'Date de première découverte indisponible.',
    'Novelty':'Nouveauté','Why it matters':'Pourquoi cette piste compte','How to apply':'Comment l’appliquer',
    'Why this opportunity':'Pourquoi cette piste','Feasibility':'Faisabilité','Cost':'Coût',
    'Integration effort':'Effort d’intégration','Uncertainty':'Incertitude','Next action':'Prochaine action',
    'Publication date: not verified.':'Date de publication : non vérifiée.',
    'Your investigation':'Votre investigation','Prerequisites':'Prérequis','Investigation notes':'Notes d’investigation',
    'Progress':'Avancement','Not started':'Non commencé','Investigating':'En cours','Completed':'Terminé',
    'Save notes and progress':'Enregistrer les notes et l’avancement','Investigation notes saved.':'Notes d’investigation enregistrées.',
    'Undo dismissal':'Annuler le rejet','Dismissal undone.':'Rejet annulé.','Remember':'Mémoriser',
    'Remembered in this browser.':'Mémorisée dans ce navigateur.','Explore':'Explorer',
    'Exploration opened.':'Exploration ouverte.','Dismiss':'Écarter','Remove from saved':'Retirer des éléments enregistrés',
    'Removed from saved opportunities.':'Piste retirée des éléments enregistrés.',
    'Project understanding':'Compréhension du projet','Your clarification':'Votre précision',
    'Discovery results':'Résultats de la recherche','No active opportunities in the latest discovery.':'Aucune piste active dans la dernière recherche.',
    'No saved or exploring opportunities yet.':'Aucune piste enregistrée ou en cours d’exploration.',
    'No dismissed opportunities.':'Aucune piste écartée.','Project changed.':'Projet modifié.',
    'New project created.':'Nouveau projet créé.','Review the extracted text before discovery.':'Vérifiez le texte extrait avant la recherche.',
    'Repository could not be read.':'Impossible de lire le dépôt.',
    'Describe your project in at least 20 characters.':'Décrivez votre projet en au moins 20 caractères.',
    'Browser storage is unavailable. Discovery was not started.':'Le stockage du navigateur est indisponible. La recherche n’a pas été lancée.',
    'Enter a clarification of up to 2,000 characters.':'Saisissez une précision de 2 000 caractères maximum.',
    'Discovery is in progress…':'Recherche en cours…','Discover AI opportunities':'Découvrir des pistes IA',
    'Discovery did not complete.':'La recherche n’a pas abouti.','Discovery failed.':'La recherche a échoué.',
    'More context is needed.':'Davantage de contexte est nécessaire.','Potential opportunities are ready to review.':'Des pistes potentielles sont prêtes à examiner.',
    'No supported opportunities found.':'Aucune piste étayée trouvée.',
    'Share optional feedback':'Donner un avis facultatif','Reason':'Motif','Choose a reason':'Choisir un motif',
    'Already known':'Déjà connue','Already implemented':'Déjà mise en œuvre','Not relevant':'Non pertinente',
    'Too expensive':'Trop coûteuse','Too complex':'Trop complexe','Insufficient evidence':'Sources insuffisantes',
    'Insufficient novelty':'Nouveauté insuffisante','Valuable and worth exploring':'Utile et à explorer',
    'Optional comment (up to 500 characters)':'Commentaire facultatif (500 caractères maximum)',
    'Send feedback':'Envoyer l’avis','Choose a reason or skip feedback.':'Choisissez un motif ou ignorez cette étape.',
    'Rate this discovery (optional)':'Évaluer cette recherche (facultatif)','Overall usefulness':'Utilité globale',
    'Relevance':'Pertinence','Novelty to you':'Nouveauté pour vous','Actionability':'Possibilité d’agir',
    'Skip':'Ignorer','Save':'Enregistrer','Thank you. Your feedback was saved.':'Merci. Votre avis a été enregistré.',
    'Feedback could not be saved. Your discovery remains available.':'Impossible d’enregistrer votre avis. Votre recherche reste disponible.'
  };
  window.WhatNextI18n={t:key=>resources[language][key]||resources.en[key]||key,
    ui:text=>language==='fr'?(workspaceFr[text]||text):text};
  // Only fixed interface nodes are translated. Never inspect project content,
  // model responses or source quotations for text to replace.
  if(language==='fr'){
    const fixed=[
      ['.topbar > span','Voir plus loin. Décider mieux.'],
      ['.signature-copy .eyebrow','L’INTELLIGENCE EN MOUVEMENT'],
      ['#signature-heading','Découvrez ce qui pourrait faire avancer votre projet.'],
      ['.signature-copy .copy','WhatNext Lens trouve et évalue des pistes pertinentes pour votre projet, explique leur valeur potentielle et vous aide à choisir celles qui méritent votre attention.'],
      ['.signature-footnote','Votre projet définit la direction.'],
      ['.project-panel h2','Votre projet'],['label[for="project-select"]','Projet de l’espace de travail'],
      ['#new-project','Nouveau projet'],['.project-panel > p.meta:first-of-type','Modifiez cette description pour mettre à jour le projet actuel. Choisissez Nouveau projet pour créer un autre projet.'],
      ['label[for="project-text"]','Projet, objectifs, capacités actuelles et limites'],
      ['label[for="project-file"]','Ou choisissez un fichier PDF ou TXT'],
      ['label[for="github-url"]','Ou saisissez l’URL d’un dépôt GitHub public'],['#read-github','Lire le dépôt'],
      ['label[for="access-code"]','Code d’accès à l’espace de travail'],['#discover','Découvrir des pistes IA'],
      ['#discovery-activity strong','Exploration des possibilités de votre projet'],['#discovery-activity p','Recherche en cours.'],
      ['#workspace-heading','Votre espace de pistes'],['.workspace > p.meta','Retrouvez ici votre travail enregistré sans relancer la recherche.'],
      ['footer span','Vos sources. Votre prochaine étape. Votre choix.']
    ];
    for(const [selector,value] of fixed){const node=document.querySelector(selector);if(node)node.textContent=value;}
    const select=document.querySelector('#project-select');if(select)select.setAttribute('aria-label','Projet de l’espace de travail');
    const disclosure=document.querySelectorAll('.project-panel > p.meta')[1];
    if(disclosure)disclosure.textContent='Les fichiers sont lus dans votre navigateur. Le texte du projet et un bref historique des recommandations et décisions sont envoyés au fournisseur IA configuré pendant la recherche. Les requêtes de recherche sont envoyées au fournisseur de recherche. Votre espace est stocké uniquement dans ce navigateur ; il n’est pas synchronisé entre appareils ou adresses de déploiement.';
  }
  const label=document.createElement('label');label.textContent=resources[language].language+' ';
  const select=document.createElement('select');select.id='language-select';select.setAttribute('aria-label',resources[language].language);
  for(const [code,name] of [['en','English'],['fr','Français']]){const option=document.createElement('option');option.value=code;option.textContent=name;option.selected=code===language;select.append(option);}
  select.onchange=()=>{try{localStorage.setItem('nextwise.language',select.value);}catch(_){}location.reload();};
  label.append(select);document.querySelector('.topbar').append(label);
})();
