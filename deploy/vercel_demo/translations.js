'use strict';
// Interface copy only. Project text, model output and source quotations are never translated here.
(() => {
  const resources={
    en:{language:'Language',checking:'Checking beta access…',prompt:'Explore the synthetic demo or sign in to check beta access.',
      demo:'Explore demo',join:'Join the beta / Sign in',signin:'Sign in with Google',signinUnavailable:'Sign-in is unavailable. Please try again later.',
      waiting:'You are on the beta waiting list. Sign in again to check for an available place.',denied:'This account does not currently have beta access.',
      check:'Check again',signout:'Sign out',delete:'Delete this local workspace',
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
  window.WhatNextI18n={t:key=>resources[language][key]||resources.en[key]||key};
  const label=document.createElement('label');label.textContent=resources[language].language+' ';
  const select=document.createElement('select');select.id='language-select';select.setAttribute('aria-label',resources[language].language);
  for(const [code,name] of [['en','English'],['fr','Français']]){const option=document.createElement('option');option.value=code;option.textContent=name;option.selected=code===language;select.append(option);}
  select.onchange=()=>{try{localStorage.setItem('nextwise.language',select.value);}catch(_){}location.reload();};
  label.append(select);document.querySelector('.topbar').append(label);
})();
