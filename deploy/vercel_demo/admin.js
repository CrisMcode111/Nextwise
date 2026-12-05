'use strict';
(() => {
  const status=document.querySelector('#admin-status'), overview=document.querySelector('#admin-overview'), shutdown=document.querySelector('#admin-shutdown');
  const fr=window.NEXTWISE_LANGUAGE==='fr';
  if(fr)document.title='Administration de la bêta | WhatNext Lens';
  const french={'Beta administration':'Administration de la bêta','Return to application':'Retour à l’application',
    'This overview is available only to the configured owner after sign-in.':'Cet aperçu est réservé au propriétaire configuré après connexion.',
    'Refresh':'Actualiser','Stop new discovery stages':'Arrêter les nouvelles étapes de recherche','Loading overview…':'Chargement de l’aperçu…',
    'Overview updated.':'Aperçu actualisé.','Administration is unavailable. Sign in with the configured owner account and try again.':'Administration indisponible. Connectez-vous avec le compte propriétaire configuré et réessayez.',
    'Shutdown could not be confirmed. Refresh and retry.':'L’arrêt n’a pas pu être confirmé. Actualisez et réessayez.',
    'Stop new discovery stages? Already incurred charges cannot be cancelled.':'Arrêter les nouvelles étapes de recherche ? Les frais déjà engagés ne peuvent pas être annulés.',
    'Controls and capacity':'Contrôles et capacité','Registration enabled':'Inscriptions ouvertes','Discovery enabled':'Recherche activée',
    'Financial exposure accepted':'Exposition financière acceptée','Admission capacity':'Capacité d’admission',
    'Individual daily limit':'Limite individuelle quotidienne','Individual monthly limit':'Limite individuelle mensuelle',
    'Global daily limit':'Limite globale quotidienne','Global monthly limit':'Limite globale mensuelle','Quota timezone':'Fuseau horaire des quotas',
    'Access and usage':'Accès et utilisation','admitted':'admis','waiting':'en attente','suspended':'suspendus','revoked':'révoqués',
    'Discoveries today':'Recherches aujourd’hui','Discoveries this month':'Recherches ce mois','Active discoveries':'Recherches actives',
    'Interrupted discoveries':'Recherches interrompues','Usage uncertain':'Utilisation incertaine','Completed discoveries':'Recherches terminées',
    'Recorded cost data':'Données de coût enregistrées','Estimated micro-USD':'Micro-USD estimés','Records with an estimate':'Enregistrements avec estimation',
    'Recorded confirmed micro-USD':'Micro-USD confirmés enregistrés','Records with confirmed cost':'Enregistrements avec coût confirmé',
    'Amounts reflect recorded fields only. Missing records are not zero cost; request quotas are not a monetary cap. Already incurred provider charges cannot be cancelled by shutdown.':'Les montants reflètent uniquement les champs enregistrés. Une donnée absente ne signifie pas un coût nul ; les quotas de requêtes ne sont pas un plafond financier. L’arrêt ne peut pas annuler les frais déjà engagés.',
    'Provider-reported model tokens':'Jetons du modèle déclarés par le fournisseur',
    'Reported tokens are not confirmed billing. Calls without recorded responses or token fields remain unknown.':'Les jetons déclarés ne sont pas une facture confirmée. Les appels sans réponse ou sans champs de jetons enregistrés restent inconnus.',
    'Authorized model calls':'Appels au modèle autorisés','Responses recorded':'Réponses enregistrées','Reported input tokens':'Jetons d’entrée déclarés',
    'Reported output tokens':'Jetons de sortie déclarés','Reported cached input tokens':'Jetons d’entrée en cache déclarés',
    'Responses missing input tokens':'Réponses sans jetons d’entrée','Responses missing output tokens':'Réponses sans jetons de sortie',
    'Responses missing cached tokens':'Réponses sans jetons en cache','Optional feedback':'Avis facultatifs',
    'Responses are voluntary and do not represent overall user satisfaction.':'Les réponses sont facultatives et ne représentent pas la satisfaction globale.',
    'usefulness':'utilité','relevance':'pertinence','novelty':'nouveauté','feasibility':'faisabilité','actionability':'possibilité d’agir',
    'Cases open or under review':'Dossiers ouverts ou en cours d’examen','Not recorded':'Non enregistré','true':'oui','false':'non',
    'Open registration':'Ouvrir les inscriptions','Close registration':'Fermer les inscriptions',
    'Opening registration requires legal approval configured on the server.':'L’ouverture des inscriptions nécessite une approbation juridique configurée sur le serveur.',
    'Registration could not be changed. Refresh and retry.':'Les inscriptions n’ont pas pu être modifiées. Actualisez et réessayez.',
    'Update limits':'Modifier les limites','Save limits':'Enregistrer les limites',
    'Limits must be whole numbers within the indicated ranges.':'Les limites doivent être des nombres entiers dans les plages indiquées.',
    'Limits could not be saved. Refresh and retry.':'Les limites n’ont pas pu être enregistrées. Actualisez et réessayez.',
    'Reducing capacity does not automatically remove admitted users.':'Réduire la capacité ne retire pas automatiquement les utilisateurs admis.',
    'User access':'Accès des utilisateurs','Load users':'Charger les utilisateurs','Showing up to 200 users, oldest queue entries first.':'Affichage de 200 utilisateurs au maximum, par ordre d’arrivée.',
    'Suspend':'Suspendre','Revoke':'Révoquer','Return to queue':'Remettre en attente',
    'Restored users return to the queue; admission still follows capacity and queue order.':'Les utilisateurs rétablis retournent en attente ; l’admission respecte toujours la capacité et l’ordre de la file.',
    'Users could not be loaded.':'Impossible de charger les utilisateurs.','User state could not be changed. Refresh and retry.':'L’état de l’utilisateur n’a pas pu être modifié. Actualisez et réessayez.'};
  Object.assign(french,{'Next page':'Page suivante','Queue order can change as access states change.':'L’ordre de la file peut changer lorsque les accès changent.'});
  Object.assign(french,{'Investigation review':'Examen des dossiers','Load cases':'Charger les dossiers',
    'Showing the 100 most recent cases.':'Affichage des 100 dossiers les plus récents.',
    'Observations are signals, not confirmed defects. Do not enter private project information.':'Les observations sont des signaux, pas des défauts confirmés. Ne saisissez pas de données privées de projet.',
    'Hypothesis':'Hypothèse','Resolution':'Conclusion','Human validated':'Validé par une personne','Save review':'Enregistrer l’examen',
    'Cases could not be loaded.':'Impossible de charger les dossiers.','Case could not be saved. Refresh and retry.':'Impossible d’enregistrer le dossier. Actualisez et réessayez.',
    'open':'ouvert','under_review':'en cours d’examen','confirmed':'confirmé','rejected':'rejeté','inconclusive':'non concluant','resolved':'résolu'});
  Object.assign(french,{'Evolution records':'Dossiers d’évolution','Load records':'Charger les dossiers','Create draft':'Créer un brouillon',
    'Case ID':'Identifiant du dossier','Record type':'Type de dossier','Generalized finding':'Constat généralisé',
    'Affected component':'Composant concerné','Baseline version':'Version de référence','Candidate version':'Version candidate',
    'Evaluation criteria':'Critères d’évaluation','Experiment outcome':'Résultat de l’expérience','Rollback reference':'Référence de retour arrière',
    'Approve':'Approuver','Reject':'Rejeter','Records could not be loaded.':'Impossible de charger les dossiers d’évolution.',
    'Record could not be saved. Check its fields and retry.':'Impossible d’enregistrer le dossier. Vérifiez les champs et réessayez.',
    'Approval requires a human-validated case and complete experiment and rollback details.':'L’approbation nécessite un dossier validé par une personne et des détails complets sur l’expérience et le retour arrière.',
    'Observation':'Observation','Engine version':'Version du moteur','Feedback observations':'Observations issues des avis'});
  Object.assign(french,{'Edit draft':'Modifier le brouillon','Save draft':'Enregistrer le brouillon','Cancel edit':'Annuler la modification'});
  Object.assign(french,{'Showing up to 100 records per page.':'Affichage de 100 dossiers maximum par page.'});
  Object.assign(french,{'Administrative audit':'Historique administratif','Load audit history':'Charger l’historique','Audit history could not be loaded.':'Impossible de charger l’historique.','Actor':'Auteur','Target user':'Utilisateur concerné','Details':'Détails','Time':'Date et heure'});
  Object.assign(french,{'Account data export':'Export des donn\u00e9es du compte','User ID':'Identifiant utilisateur','Load JSON page':'Charger une page JSON','Download JSON':'T\u00e9l\u00e9charger le JSON','Account':'Compte','Discoveries':'Recherches','Feedback':'Avis','Export could not be loaded.':'Impossible de charger l\u2019export.','Export includes account, discovery and feedback records only; browser-local projects and authentication provider data are separate.':'L\u2019export inclut uniquement le compte, les recherches et les avis ; les projets locaux et les donn\u00e9es du fournisseur d\u2019authentification sont distincts.'});
  Object.assign(french,{'Recommendation metadata':'M\u00e9tadonn\u00e9es des recommandations','Attempt metadata':'M\u00e9tadonn\u00e9es des tentatives','Export includes account, discovery, feedback, recommendation and attempt metadata; browser-local projects and authentication provider data are separate.':'L\u2019export inclut les donn\u00e9es du compte, des recherches, des avis, des recommandations et des tentatives ; les projets locaux et les donn\u00e9es du fournisseur d\u2019authentification sont distincts.'});
  Object.assign(french,{'Feedback retention':'Conservation des avis','Remove a batch of feedback older than 90 days':'Supprimer un lot d’avis de plus de 90 jours','This permanently removes up to 100 expired feedback events and their links. Discovery usage, accounts and investigation text remain. Run again until zero.':'Cette action supprime définitivement jusqu’à 100 avis expirés et leurs liens. Les recherches, comptes et textes des dossiers restent conservés. Répétez jusqu’à zéro.','Remove expired feedback?':'Supprimer les avis expirés ?','Expired feedback removed: ':'Avis expirés supprimés : ','Feedback cleanup failed.':'Échec du nettoyage des avis.'});
  french['This permanently removes up to 100 expired feedback events and their links. Discovery usage, accounts and investigation text remain. Repeat later to check for more.']='Cette action supprime définitivement jusqu’à 100 avis expirés et leurs liens. Les recherches, comptes et textes des dossiers restent conservés. Vérifiez à nouveau plus tard.';
  Object.assign(french,{'Account application data erasure':'Suppression des données applicatives du compte','After verifying the request, revoke access and remove application feedback and recommendation metadata in batches. Usage and audit records remain for quota and accounting. Authentication-provider data, browser-local data and investigation text require separate review.':'Après vérification de la demande, révoquez l’accès et supprimez par lots les avis et métadonnées des recommandations. Les registres d’utilisation et d’audit restent conservés pour les quotas et la comptabilité. Les données du fournisseur d’authentification, les données locales et les textes des dossiers nécessitent un examen séparé.','Erase account application data':'Supprimer les données applicatives du compte','Revoke this account and permanently erase its application data?':'Révoquer ce compte et supprimer définitivement ses données applicatives ?','Erasure batch removed: ':'Avis supprimés dans ce lot : ','More feedback remains; repeat the operation.':'Des avis restent à supprimer ; répétez l’opération.','An execution is still active; retry after it ends or is reconciled.':'Une exécution est encore active ; réessayez après sa fin ou sa réconciliation.','Application erasure completed. Separate data sources still require review.':'Suppression applicative terminée. Les autres sources de données doivent encore être examinées.','Account erasure failed.':'Échec de la suppression du compte.'});
  Object.assign(french,{'Shared investigation material requires review; erasure is not complete.':'Les éléments d’enquête partagés nécessitent un examen ; la suppression n’est pas terminée.'});
  Object.assign(french,{'Privacy review':'Examen de confidentialité','Load privacy review':'Charger l’examen de confidentialité','Review each referenced case or evolution before recording a justified retention decision. An optional excerpt is disclosed to this account only.':'Examinez chaque dossier ou évolution avant d’enregistrer une décision de conservation justifiée. Un extrait facultatif est communiqué uniquement à ce compte.','Retention justification':'Justification de conservation','Review date':'Date de réexamen','Approved excerpt (optional)':'Extrait approuvé (facultatif)','Record retention decision':'Enregistrer la décision de conservation','Privacy review could not be loaded or recorded.':'Impossible de charger ou d’enregistrer l’examen de confidentialité.','Reviewed privacy material':'Éléments de confidentialité examinés'});
  Object.assign(french,{'Review pending':'Examen en attente','Retained after review':'Conservé après examen','Investigation case':'Dossier d’enquête','Evolution record':'Fiche d’évolution'});
  Object.assign(french,{'An export request is still open; complete or dispose it before erasure.':'Une demande d’exportation est encore ouverte ; terminez-la ou clôturez-la avant la suppression.','A retention hold prevents erasure.':'Une mesure de conservation empêche la suppression.','Retention hold':'Mesure de conservation','Discovery ID':'Identifiant de découverte','Accounting':'Comptabilité','Security':'Sécurité','Legal':'Juridique','Add hold':'Ajouter la mesure','Release hold':'Lever la mesure','Retention hold updated.':'Mesure de conservation mise à jour.','Retention hold could not be changed.':'Impossible de modifier la mesure de conservation.'});
  Object.assign(french,{'Load retention holds':'Charger les mesures de conservation','Active':'Active','Released':'Levée','Reviewer':'Personne chargée de l’examen'});
  french['Selected application data removed. Usage and other data sources still require review.']='Données applicatives sélectionnées supprimées. L’utilisation et les autres sources de données doivent encore être examinées.';
  Object.assign(french,{'Check readiness for Auth identity deletion':'Vérifier la préparation à la suppression de l’identité Auth','This only checks readiness. Deletion in Supabase requires a separate authorized owner action. Usage and audit data remain.':'Cette action vérifie seulement la préparation. La suppression dans Supabase nécessite une action distincte autorisée du propriétaire. Les données d’utilisation et d’audit restent conservées.','Auth identity may be deleted by the owner after separate authorization.':'L’identité Auth peut être supprimée par le propriétaire après une autorisation distincte.','The current quota period or an execution is still active.':'La période de quota ou une exécution est encore active.','The identity is absent. Retained data still requires review.':'L’identité est absente. Les données conservées nécessitent encore un examen.','Historical administrator activity requires separate review.':'Une activité administrative antérieure nécessite un examen séparé.','Complete application erasure first.':'Terminez d’abord la suppression applicative.','Auth deletion readiness could not be checked.':'Impossible de vérifier la préparation à la suppression Auth.'});
  Object.assign(french,{'Provider billing observations':'Relevés de facturation des fournisseurs','Enter an owner-reviewed USD account total, not a per-discovery charge. Provider billing periods, credits, taxes and other applications may differ from the quota month. These records are not a spending cap or independent invoice verification.':'Saisissez un total de compte en USD vérifié par le propriétaire, sans l’attribuer à une recherche. Les périodes de facturation, crédits, taxes et autres applications peuvent différer du mois de quota. Ces relevés ne sont ni un plafond de dépense ni une vérification indépendante des factures.','Provider':'Fournisseur','Billing month':'Mois de facturation','Load billing record':'Charger le relevé','Owner-entered total (micro-USD)':'Total saisi par le propriétaire (micro-USD)','Source':'Source','Invoice':'Facture','Provider dashboard':'Tableau de bord du fournisseur','Record billing observation':'Enregistrer le relevé','Recorded revision':'Version enregistrée','Quota-month discoveries':'Recherches du mois de quota','Quota-month authorized model calls':'Appels de modèle autorisés du mois de quota','Quota-month authorized searches':'Recherches externes autorisées du mois de quota','Quota-month uncertain discoveries':'Recherches incertaines du mois de quota','No billing observation recorded.':'Aucun relevé enregistré.','Billing record could not be loaded.':'Impossible de charger le relevé.','Billing record could not be saved. Reload and retry.':'Impossible d’enregistrer le relevé. Rechargez et réessayez.','Enter a whole number of micro-USD within the displayed limit.':'Saisissez un nombre entier de micro-USD dans la limite indiquée.'});
  Object.assign(french,{'Latest 25 billing revisions':'25 dernières versions du relevé','Recorded by':'Enregistré par'});
  Object.assign(french,{'Quota-month model usage (response-reported)':'Utilisation du modèle du mois de quota (déclarée dans les réponses)','Recorded responses':'Réponses enregistrées','Authorized calls without a recorded response':'Appels autorisés sans réponse enregistrée','Reported input tokens':'Jetons d’entrée déclarés','Reported output tokens':'Jetons de sortie déclarés','Reported cached input tokens':'Jetons d’entrée en cache déclarés','Responses missing input tokens':'Réponses sans jetons d’entrée','Responses missing output tokens':'Réponses sans jetons de sortie','Responses missing cached input tokens':'Réponses sans jetons d’entrée en cache','Unknown':'Inconnu'});
  Object.assign(french,{'Load linked observations':'Charger les observations liées','Structured signals only; comments, identities and project content are not shown. Links may be removed by retention.':'Signaux structurés uniquement ; les commentaires, identités et contenus de projet ne sont pas affichés. Les liens peuvent être supprimés selon la politique de conservation.','Event ID':'Identifiant de l’événement','Discovery ID':'Identifiant de la recherche','Recommendation ID':'Identifiant de la recommandation','Event type':'Type d’événement','Evaluation':'Évaluation','Linked observations could not be loaded.':'Impossible de charger les observations liées.'});
  Object.assign(french,{'evidence':'preuves','missing_source_date':'date de publication de la source absente','source_metadata':'métadonnées de la source','A returned recommendation had no usable search-provider publication date. This is a review signal, not proof of a defect or of the development date.':'Une recommandation renvoyée ne comporte pas de date de publication exploitable fournie par le moteur de recherche. Ce signal appelle un examen ; il ne prouve ni un défaut ni la date du développement.'});
  Object.assign(french,{'Related case':'Dossier associé','Related case IDs (one per line)':'Identifiants des dossiers associés (un par ligne)','Save related cases':'Enregistrer les dossiers associés','Signal count':'Nombre de signaux','Investigation signals':'Signaux d’investigation','Account administration':'Administration du compte',
    'Export includes account, discovery, feedback, recommendation, attempt and investigation signal metadata; browser-local projects and authentication provider data are separate.':'L’export inclut les métadonnées du compte, des recherches, des avis, des recommandations, des tentatives et des signaux d’investigation ; les projets locaux et les données du fournisseur d’authentification sont distincts.',
    'Export includes account, discovery, feedback, recommendation, attempt, investigation signal and account administration metadata; browser-local projects and authentication provider data are separate.':'L’export inclut les métadonnées du compte, des recherches, des avis, des recommandations, des tentatives, des signaux d’investigation et de l’administration du compte ; les projets locaux et les données du fournisseur d’authentification sont distincts.',
    'inconsistent_source_metadata':'métadonnées de source incohérentes','repeated_recommendation_reference':'référence de recommandation répétée','blind_spot':'angle mort',
    'The same source URL had conflicting usable search-provider publication dates within one discovery. This does not establish which date is correct.':'La même adresse de source présentait des dates de publication utilisables contradictoires dans une recherche. Cela ne permet pas de déterminer la date correcte.',
    'At least two otherwise eligible candidates referenced the same source within one discovery. This is a review signal, not proof of duplicate recommendations.':'Au moins deux propositions admissibles citent la même source dans une recherche. Ce signal appelle un examen et ne prouve pas une duplication.'});
  Object.assign(french,{'quotation_validation_failure':'échec de validation de citation','evidence_validation':'validation des preuves','Quotation failures':'Citations non concordantes','One or more candidate quotations did not match their supplied source excerpts. Matching does not establish source truth; review is required.':'Une ou plusieurs citations proposées ne correspondent pas aux extraits fournis. Une correspondance ne garantit pas la véracité de la source ; un examen est nécessaire.'});
  Object.assign(french,{'Action':'Action','Status':'État','reason':'motif','execution_signal':'signal d’exécution',
    'already_known':'déjà connue','already_implemented':'déjà mise en œuvre','not_relevant':'non pertinente',
    'too_expensive':'trop coûteuse','too_complex':'trop complexe','insufficient_evidence':'preuves insuffisantes',
    'insufficient_novelty':'nouveauté insuffisante','valuable':'utile','relevance_concern':'problème de pertinence',
    'cost_concern':'problème de coût','complexity_concern':'problème de complexité',
    'draft':'brouillon','approved':'approuvé','yes':'oui','no':'non','low_feasibility':'faible faisabilité',
    'A user rated discovery feasibility 1 or 2 out of 5. Review is required; this is not a confirmed defect.':'Un utilisateur a évalué la faisabilité de la recherche à 1 ou 2 sur 5. Un examen est nécessaire ; ce n’est pas un défaut confirmé.'});
  for(const [code,label] of Object.entries({insufficient_evidence:'preuves insuffisantes',relevance_concern:'problème de pertinence',
    already_implemented:'déjà mise en œuvre',cost_concern:'problème de coût',complexity_concern:'problème de complexité',
    insufficient_novelty:'nouveauté insuffisante'})){
    french[`A user submitted the structured signal ${code}. Review is required; this is not a confirmed defect.`]=
      `Un utilisateur a transmis le signal structuré « ${label} ». Un examen est nécessaire ; ce n’est pas un défaut confirmé.`;
  }
  Object.assign(french,window.NextwisePrivacy.translations);
  Object.assign(french,{'Usage retention':'Conservation des données d’utilisation',
    'Remove a batch of expired usage':'Supprimer un lot de données d’utilisation expirées',
    'Remove eligible usage older than 90 days?':'Supprimer les données d’utilisation admissibles de plus de 90 jours ?',
    'Up to ten eligible records are removed per operation. Active periods, unresolved usage, holds and review evidence are protected.':'Dix enregistrements admissibles au maximum sont supprimés par opération. Les périodes actives, les utilisations non résolues, les mesures de conservation et les preuves en cours d’examen sont protégées.',
    'Expired usage removed: ':'Données d’utilisation expirées supprimées : ',
    'Usage cleanup failed.':'Échec du nettoyage des données d’utilisation.'});
  Object.assign(french,{'Disposal reason':'Motif de clôture','Dispose export request':'Clôturer la demande d’export',
    'Dispose this export request? It can no longer be reviewed or exported.':'Clôturer cette demande d’export ? Elle ne pourra plus être examinée ni exportée.',
    'Export request disposed.':'Demande d’export clôturée.','Export request could not be disposed.':'Impossible de clôturer la demande d’export.'});
  Object.assign(french,{'Independent export request':'Demande indépendante d’export',
    'Start export request':'Créer la demande d’export','Export request ID':'Identifiant de la demande d’export',
    'Load export review':'Charger l’examen de l’export','Inspect export material':'Examiner les éléments à exporter',
    'Decision reason':'Motif de la décision','Record export decision':'Enregistrer la décision d’export',
    'Generate complete JSON export':'Générer l’export JSON complet',
    'Export request could not be started. Confirm the account exists and no execution or erasure is active.':'Impossible de créer la demande. Vérifiez le compte et l’absence d’exécution ou de suppression en cours.',
    'Export review could not be loaded or saved.':'Impossible de charger ou d’enregistrer l’examen de l’export.',
    'Export is incomplete or changed. Review all items and try again.':'L’export est incomplet ou a changé. Examinez tous les éléments et réessayez.',
    'Export request created.':'Demande d’export créée.','Export review pending':'Examen de l’export en attente',
    'Justified omission':'Omission justifiée','Reviewed disclosure':'Communication examinée',
    'Review every item and approve only material belonging to this subject. A blank excerpt records a justified omission.':'Examinez chaque élément et approuvez uniquement les données de cette personne. Un extrait vide enregistre une omission justifiée.',
    'The export covers application records available now and the shared-material inventory captured when this request began. Browser, authentication provider and external records are separate.':'L’export couvre les données applicatives disponibles et les éléments partagés recensés au début de la demande. Les données du navigateur, du fournisseur d’authentification et des services externes sont distinctes.'});
  french['If new shared material appears, start a new export request.']='Si de nouveaux éléments partagés apparaissent, créez une nouvelle demande d’export.';
  // Audit action codes are stable identifiers; show readable labels without altering stored records.
  const auditActions={
    discovery_shutdown:['Discovery stopped','Recherche arrêtée'], limits_updated:['Limits updated','Limites modifiées'],
    user_state_changed:['User access changed','Accès utilisateur modifié'], registration_changed:['Registration changed','Inscriptions modifiées'],
    case_reviewed:['Case reviewed','Dossier examiné'], evolution_created:['Evolution draft created','Brouillon d’évolution créé'],
    evolution_decided:['Evolution decision recorded','Décision d’évolution enregistrée'], evolution_edited:['Evolution draft edited','Brouillon d’évolution modifié'],
    expired_feedback_removed:['Expired feedback removed','Avis expirés supprimés'], expired_usage_removed:['Expired usage removed','Données d’utilisation expirées supprimées'], privacy_export_disposed:['Export request disposed','Demande d’export clôturée'], account_erasure_started:['Account erasure started','Suppression du compte commencée'],
    account_feedback_erased:['Account feedback erased','Avis du compte supprimés'], account_application_erasure_completed:['Application erasure completed','Suppression applicative terminée'],
    auth_deletion_prepared:['Auth deletion prepared','Suppression Auth préparée'], billing_observation_recorded:['Billing observation recorded','Relevé de facturation enregistré'],
    evolution_related_cases_updated:['Related cases updated','Dossiers associés modifiés'],
    privacy_review_retention_decided:['Privacy retention reviewed','Conservation examinée pour la confidentialité'],
    retention_hold_added:['Retention hold added','Mesure de conservation ajoutée'], retention_hold_released:['Retention hold released','Mesure de conservation levée'],
    privacy_review_text_changed:['Shared text reviewed','Texte partagé examiné'], privacy_review_text_finalized:['Shared text decision finalized','Décision sur le texte partagé finalisée']
  };
  const auditAction=code=>auditActions[code] ? auditActions[code][fr?1:0]+' ('+code+')' : code;
  const tr=text=>fr?(french[text]||text):text;
  for(const [selector,text] of [['#admin-title','Beta administration'],['#admin-return','Return to application'],
    ['#admin-description','This overview is available only to the configured owner after sign-in.'],['#admin-refresh','Refresh'],
    ['#admin-shutdown','Stop new discovery stages']]){const n=document.querySelector(selector);if(n)n.textContent=tr(text);}
  const add=(tag,text,parent)=>{const node=document.createElement(tag);node.textContent=tr(text);parent.append(node);return node;};
  const row=(parent,label,value,raw=false)=>{
    let display=value===null||value===undefined?tr('Not recorded'):raw?String(value):tr(String(value));
    if(label==='Time'&&typeof value==='string'&&!Number.isNaN(Date.parse(value)))
      display=new Date(value).toLocaleString(fr?'fr':'en',{dateStyle:'long',timeStyle:'short'});
    return add('p',tr(label)+': '+display,parent);
  };
  async function load(){
    overview.replaceChildren();shutdown.hidden=true;status.textContent=tr('Loading overview…');
    try{
      const response=await fetch('/api/admin/overview',{method:'POST',credentials:'same-origin',cache:'no-store'});
      if(!response.ok)throw Error();const data=await response.json();
      const s=data.settings,u=data.usage;
      if(!s||!u||!data.feedback)throw Error();
      add('h2','Controls and capacity',overview);
      for(const [label,key] of [['Registration enabled','registration_enabled'],['Discovery enabled','discovery_enabled'],
        ['Financial exposure accepted','financial_exposure_accepted'],['Admission capacity','max_admitted'],['Individual daily limit','user_daily'],
        ['Individual monthly limit','user_monthly'],['Global daily limit','global_daily'],['Global monthly limit','global_monthly'],['Quota timezone','quota_timezone']])row(overview,label,s[key]);
      add('p','Opening registration requires legal approval configured on the server.',overview);
      const registration=add('button',s.registration_enabled?'Close registration':'Open registration',overview);
      registration.type='button';registration.className='button quiet';
      registration.onclick=async()=>{registration.disabled=true;try{
        const response=await fetch('/api/admin/registration',{method:'POST',credentials:'same-origin',cache:'no-store',
          headers:{'Content-Type':'application/json'},body:JSON.stringify({version:s.version,enabled:!s.registration_enabled})});
        if(!response.ok)throw Error();await load();
      }catch(_){status.textContent=tr('Registration could not be changed. Refresh and retry.');registration.disabled=false;}};
      add('h3','Update limits',overview);
      add('p','Reducing capacity does not automatically remove admitted users.',overview);
      const inputs={};
      for(const [label,key,max] of [['Admission capacity','max_admitted',10000],['Individual daily limit','user_daily',10000],
        ['Individual monthly limit','user_monthly',10000],['Global daily limit','global_daily',100000],['Global monthly limit','global_monthly',100000]]){
        const container=add('label',tr(label)+' (0–'+max+')',overview), input=document.createElement('input');
        input.type='number';input.min='0';input.max=String(max);input.step='1';input.value=String(s[key]);container.append(input);inputs[key]=input;
      }
      const save=add('button','Save limits',overview);save.type='button';save.className='button quiet';
      save.onclick=async()=>{
        const values={version:s.version};for(const [key,input] of Object.entries(inputs)){
          const value=input.valueAsNumber;if(!Number.isInteger(value)||value<0||value>Number(input.max)){status.textContent=tr('Limits must be whole numbers within the indicated ranges.');return;}values[key]=value;
        }
        save.disabled=true;
        try{const response=await fetch('/api/admin/limits',{method:'POST',credentials:'same-origin',cache:'no-store',
          headers:{'Content-Type':'application/json'},body:JSON.stringify(values)});if(!response.ok)throw Error();await load();}
        catch(_){status.textContent=tr('Limits could not be saved. Refresh and retry.');save.disabled=false;}
      };
      add('h2','Access and usage',overview);
      for(const key of ['admitted','waiting','suspended','revoked'])row(overview,key,data.users?.[key]||0);
      add('h3','User access',overview);add('p','Restored users return to the queue; admission still follows capacity and queue order.',overview);
      const users=add('div','',overview),showUsers=add('button','Load users',overview);showUsers.type='button';showUsers.className='button quiet';
      let cursor=null;
      showUsers.onclick=async()=>{
        users.replaceChildren();showUsers.disabled=true;
        try{
          const response=await fetch('/api/admin/users-page',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(cursor||{after_time:null,after_user:null})});if(!response.ok)throw Error();
          const data=await response.json();if(!Array.isArray(data.users))throw Error();
          add('p','Queue order can change as access states change.',users);
          for(const user of data.users){
            const line=add('div','',users);row(line,user.user_id,tr(user.status));
            for(const [state,label] of [['suspended','Suspend'],['revoked','Revoke'],['waiting','Return to queue']]){
              if(state===user.status || (state==='waiting'&&!['suspended','revoked'].includes(user.status)))continue;
              const action=add('button',label,line);action.type='button';action.className='button quiet';
              action.onclick=async()=>{action.disabled=true;try{
                const result=await fetch('/api/admin/user-state',{method:'POST',credentials:'same-origin',cache:'no-store',
                  headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:user.user_id,expected:user.status,state})});
                if(!result.ok)throw Error();await load();
              }catch(_){status.textContent=tr('User state could not be changed. Refresh and retry.');action.disabled=false;}};
            }
          }
          if(data.next){const next=add('button','Next page',users);next.type='button';next.className='button quiet';
            next.onclick=()=>{cursor=data.next;return showUsers.onclick();};}
        }catch(_){status.textContent=tr('Users could not be loaded.');}finally{showUsers.disabled=false;}
      };
      for(const [label,key] of [['Discoveries today','daily'],['Discoveries this month','monthly'],['Active discoveries','active'],
        ['Interrupted discoveries','interrupted'],['Usage uncertain','uncertain'],['Completed discoveries','completed']])row(overview,label,u[key]);
      add('h2','Recorded cost data',overview);
      add('p','Amounts reflect recorded fields only. Missing records are not zero cost; request quotas are not a monetary cap. Already incurred provider charges cannot be cancelled by shutdown.',overview);
      row(overview,'Estimated micro-USD',u.estimated_cost_microusd);row(overview,'Records with an estimate',u.estimated_cost_records);
      row(overview,'Recorded confirmed micro-USD',u.recorded_confirmed_cost_microusd);row(overview,'Records with confirmed cost',u.recorded_confirmed_cost_records);
      if(data.model_usage){const m=data.model_usage;add('h2','Provider-reported model tokens',overview);
        add('p','Reported tokens are not confirmed billing. Calls without recorded responses or token fields remain unknown.',overview);
        for(const [label,key] of [['Authorized model calls','authorized_model_calls'],['Responses recorded','responses_recorded'],
          ['Reported input tokens','input_tokens_reported'],['Reported output tokens','output_tokens_reported'],
          ['Reported cached input tokens','cached_input_tokens_reported'],['Responses missing input tokens','missing_input_reports'],
          ['Responses missing output tokens','missing_output_reports'],['Responses missing cached tokens','missing_cached_reports']])row(overview,label,m[key]);}
      add('h2','Provider billing observations',overview);
      add('p','Enter an owner-reviewed USD account total, not a per-discovery charge. Provider billing periods, credits, taxes and other applications may differ from the quota month. These records are not a spending cap or independent invoice verification.',overview);
      const billingProvider=document.createElement('select');for(const provider of ['openai','tavily']){const option=add('option',provider,billingProvider);option.value=provider;}add('label','Provider',overview).append(billingProvider);
      const billingMonth=document.createElement('input');billingMonth.type='month';add('label','Billing month',overview).append(billingMonth);
      const billingResults=add('div','',overview),billingLoad=add('button','Load billing record',overview);billingLoad.type='button';billingLoad.className='button quiet';
      const billingTotal=document.createElement('input');billingTotal.type='number';billingTotal.min='0';billingTotal.max='1000000000000';billingTotal.step='1';add('label','Owner-entered total (micro-USD)',overview).append(billingTotal);
      const billingSource=document.createElement('select');for(const [value,label] of [['invoice','Invoice'],['dashboard','Provider dashboard']]){const option=add('option',label,billingSource);option.value=value;}add('label','Source',overview).append(billingSource);
      const billingSave=add('button','Record billing observation',overview);billingSave.type='button';billingSave.className='button quiet';billingSave.disabled=true;let billingVersion=null,billingIdentity=null;
      const billingReset=()=>{billingVersion=null;billingIdentity=null;billingSave.disabled=true;billingResults.replaceChildren();};billingProvider.onchange=billingReset;billingMonth.onchange=billingReset;
      billingLoad.onclick=async()=>{billingLoad.disabled=true;billingReset();try{
        const provider=billingProvider.value,month=billingMonth.value;
        const response=await fetch('/api/admin/billing-get',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({provider,month})});
        if(!response.ok)throw Error();const result=await response.json();if(provider!==billingProvider.value||month!==billingMonth.value)return;const item=result.observation;
        billingVersion=item?.revision||0;billingIdentity=provider+'|'+month;
        if(item){row(billingResults,'Recorded revision',item.revision);row(billingResults,'Owner-entered total (micro-USD)',item.total_microusd);row(billingResults,'Source',item.source_type==='invoice'?tr('Invoice'):tr('Provider dashboard'));billingTotal.value=String(item.total_microusd);billingSource.value=item.source_type;}
        else {add('p','No billing observation recorded.',billingResults);billingTotal.value='';}
        if(!Array.isArray(result.history))throw Error();
        if(result.history.length){add('h3','Latest 25 billing revisions',billingResults);for(const h of result.history){const item=add('div','',billingResults);row(item,'Recorded revision',h.revision);row(item,'Owner-entered total (micro-USD)',h.total_microusd);row(item,'Source',h.source_type==='invoice'?tr('Invoice'):tr('Provider dashboard'));row(item,'Recorded by',h.recorded_by);row(item,'Time',h.recorded_at);}}
        for(const [label,key] of [['Quota-month discoveries','quota_month_discoveries'],['Quota-month authorized model calls','quota_month_authorized_model_calls'],['Quota-month authorized searches','quota_month_authorized_searches'],['Quota-month uncertain discoveries','quota_month_uncertain']])row(billingResults,label,result[key]);
        if(result.quota_month_model_usage){const u=result.quota_month_model_usage;add('h3','Quota-month model usage (response-reported)',billingResults);row(billingResults,'Recorded responses',u.responses_recorded);row(billingResults,'Authorized calls without a recorded response',Math.max(0,result.quota_month_authorized_model_calls-u.responses_recorded));for(const [label,key] of [['Reported input tokens','input_tokens_reported'],['Reported output tokens','output_tokens_reported'],['Reported cached input tokens','cached_input_tokens_reported'],['Responses missing input tokens','missing_input_reports'],['Responses missing output tokens','missing_output_reports'],['Responses missing cached input tokens','missing_cached_reports']])row(billingResults,label,u[key]??tr('Unknown'));}
        billingSave.disabled=false;
      }catch(_){status.textContent=tr('Billing record could not be loaded.');}finally{billingLoad.disabled=false;}};
      billingSave.onclick=async()=>{const amount=billingTotal.valueAsNumber;
        if(!Number.isSafeInteger(amount)||amount<0||amount>1000000000000){status.textContent=tr('Enter a whole number of micro-USD within the displayed limit.');return;}
        if(billingIdentity!==billingProvider.value+'|'+billingMonth.value||billingVersion===null)return;
        billingSave.disabled=true;try{
          const response=await fetch('/api/admin/billing-record',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({provider:billingProvider.value,month:billingMonth.value,expected:billingVersion,total_microusd:amount,source:billingSource.value})});
          if(!response.ok)throw Error();await billingLoad.onclick();
        }catch(_){status.textContent=tr('Billing record could not be saved. Reload and retry.');billingReset();}};
      add('h2','Optional feedback',overview);
      add('p','Responses are voluntary and do not represent overall user satisfaction.',overview);
      for(const key of ['usefulness','relevance','novelty','feasibility','actionability']){const f=data.feedback[key];if(f)row(overview,key,fr?`${f.responses} réponses / ${f.eligible} admissibles ; ${f.missing} manquantes`:`${f.responses} responses / ${f.eligible} eligible; ${f.missing} missing`);}
      add('h2','Investigation review',overview);
      add('p','Observations are signals, not confirmed defects. Do not enter private project information.',overview);
      const cases=add('div','',overview),showCases=add('button','Load cases',overview);showCases.type='button';showCases.className='button quiet';
      let caseCursor=null;
      showCases.onclick=async()=>{showCases.disabled=true;cases.replaceChildren();try{
        const response=await fetch('/api/admin/cases-page',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(caseCursor||{after_time:null,after_user:null})});
        if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.cases))throw Error();
        add('p','Showing up to 100 records per page.',cases);
        for(const c of result.cases){const item=add('div','',cases);row(item,'Case ID',c.id);row(item,c.investigator,c.trigger);row(item,'Observation',c.observation);
          row(item,'Engine version',c.engine_version);row(item,'Feedback observations',c.feedback_count);
          const observations=add('div','',item),showObservations=add('button','Load linked observations',item);showObservations.type='button';showObservations.className='button quiet';let observationCursor=null;
          showObservations.onclick=async()=>{showObservations.disabled=true;observations.replaceChildren();try{
            const response=await fetch('/api/admin/case-observations',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({case_id:c.id,...(observationCursor||{after_time:null,after_user:null})})});
            if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.observations))throw Error();
            add('p','Structured signals only; comments, identities and project content are not shown. Links may be removed by retention.',observations);
            for(const observation of result.observations){const entry=add('div','',observations);for(const [label,key] of [['Event ID','id'],['Discovery ID','discovery_id'],['Recommendation ID','recommendation_id'],['Event type','event_type'],['Evaluation','evaluation'],['Engine version','engine_version'],['Time','created_at']])row(entry,label,observation[key]);if(observation.failure_count!==undefined)row(entry,'Quotation failures',observation.failure_count);if(observation.signal_count!==undefined)row(entry,'Signal count',observation.signal_count);}
            if(result.next){const next=add('button','Next page',observations);next.type='button';next.onclick=()=>{observationCursor=result.next;return showObservations.onclick();};}
          }catch(_){status.textContent=tr('Linked observations could not be loaded.');}finally{showObservations.disabled=false;}};
          const select=document.createElement('select');for(const state of ['open','under_review','confirmed','rejected','inconclusive','resolved']){
            const option=add('option',state,select);option.value=state;if(state===c.status)option.selected=true;}item.append(select);
          const hypothesis=document.createElement('textarea');hypothesis.maxLength=1000;hypothesis.value=c.hypothesis||'';
          add('label','Hypothesis',item).append(hypothesis);
          const resolution=document.createElement('textarea');resolution.maxLength=1000;resolution.value=c.resolution||'';
          add('label','Resolution',item).append(resolution);
          const check=document.createElement('input');check.type='checkbox';check.checked=c.human_validated;
          add('label','Human validated',item).append(check);
          const saveCase=add('button','Save review',item);saveCase.type='button';saveCase.className='button quiet';
          saveCase.onclick=async()=>{saveCase.disabled=true;try{
            const saved=await fetch('/api/admin/case-review',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
              body:JSON.stringify({id:c.id,version:c.version,status:select.value,hypothesis:hypothesis.value,resolution:resolution.value,validated:check.checked})});
            if(!saved.ok)throw Error();await showCases.onclick();
          }catch(_){status.textContent=tr('Case could not be saved. Refresh and retry.');saveCase.disabled=false;}};
        }
        if(result.next){const next=add('button','Next page',cases);next.type='button';next.onclick=()=>{caseCursor=result.next;return showCases.onclick();};}
      }catch(_){status.textContent=tr('Cases could not be loaded.');}finally{showCases.disabled=false;}};
      add('h2','Evolution records',overview);
      add('p','Approval requires a human-validated case and complete experiment and rollback details.',overview);
      const fields={};for(const [label,key,max] of [['Case ID','case_id',36],['Record type','record_type',100],['Generalized finding','finding',1000],
        ['Affected component','component',200],['Baseline version','baseline',100],['Candidate version','candidate',100],
        ['Evaluation criteria','criteria',1000],['Experiment outcome','outcome',1000],['Rollback reference','rollback',200]]){
        const field=document.createElement(max>200?'textarea':'input');field.maxLength=max;add('label',label,overview).append(field);fields[key]=field;}
      const create=add('button','Create draft',overview);create.type='button';create.className='button quiet';
      let editing=null;const cancel=add('button','Cancel edit',overview);cancel.type='button';cancel.className='button quiet';cancel.hidden=true;
      cancel.onclick=()=>{editing=null;create.textContent=tr('Create draft');cancel.hidden=true;for(const field of Object.values(fields))field.value='';};
      const records=add('div','',overview),showRecords=add('button','Load records',overview);showRecords.type='button';showRecords.className='button quiet';
      let recordCursor=null;
      showRecords.onclick=async()=>{showRecords.disabled=true;records.replaceChildren();try{
        const response=await fetch('/api/admin/evolutions-page',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(recordCursor||{after_time:null,after_user:null})});
        if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.records))throw Error();
        add('p','Showing up to 100 records per page.',records);
        for(const record of result.records){const item=add('div','',records);
          for(const [label,key] of [['Case ID','case_id'],['Record type','record_type'],['Generalized finding','generalized_finding'],
            ['Affected component','affected_component'],['Baseline version','baseline_version'],['Candidate version','candidate_version'],
            ['Evaluation criteria','evaluation_criteria'],['Experiment outcome','experiment_outcome'],['Rollback reference','rollback_reference'],['Status','approval_state']])row(item,label,record[key],key!=='approval_state');
          for(const related of (record.related_cases||[])) row(item,'Related case',related.id+' · '+related.engine_version+' · '+tr(related.trigger)+' · '+tr(related.status),true);
          if(record.approval_state==='draft'){
            const related=document.createElement('textarea');related.maxLength=800;related.value=(record.related_cases||[]).map(c=>c.id).join('\n');
            add('label','Related case IDs (one per line)',item).append(related);
            const saveRelated=add('button','Save related cases',item);saveRelated.type='button';saveRelated.className='button quiet';
            saveRelated.onclick=async()=>{saveRelated.disabled=true;try{
              const response=await fetch('/api/admin/evolution-related',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
                body:JSON.stringify({id:record.id,version:record.record_version,case_ids:related.value.split(/\s+/).filter(Boolean)})});
              if(!response.ok)throw Error();await showRecords.onclick();
            }catch(_){status.textContent=tr('Record could not be saved. Check its fields and retry.');saveRelated.disabled=false;}};
            const edit=add('button','Edit draft',item);edit.type='button';edit.className='button quiet';edit.onclick=()=>{
              editing={id:record.id,version:record.record_version};
              for(const [key,column] of Object.entries({case_id:'case_id',record_type:'record_type',finding:'generalized_finding',component:'affected_component',baseline:'baseline_version',candidate:'candidate_version',criteria:'evaluation_criteria',outcome:'experiment_outcome',rollback:'rollback_reference'})) fields[key].value=record[column]||'';
              create.textContent=tr('Save draft');cancel.hidden=false;fields.case_id.focus();};
          }
          if(record.approval_state==='draft')for(const [decision,label] of [['approved','Approve'],['rejected','Reject']]){
            const button=add('button',label,item);button.type='button';button.className='button quiet';button.onclick=async()=>{button.disabled=true;try{
              const response=await fetch('/api/admin/evolution-decide',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
                body:JSON.stringify({id:record.id,version:record.record_version,decision})});if(!response.ok)throw Error();await showRecords.onclick();
            }catch(_){status.textContent=tr('Record could not be saved. Check its fields and retry.');button.disabled=false;}};}
        }
        if(result.next){const next=add('button','Next page',records);next.type='button';next.onclick=()=>{recordCursor=result.next;return showRecords.onclick();};}
      }catch(_){status.textContent=tr('Records could not be loaded.');}finally{showRecords.disabled=false;}};
      create.onclick=async()=>{create.disabled=true;try{const values={};for(const [key,field] of Object.entries(fields))values[key]=field.value;
        if(editing)Object.assign(values,editing);
        const response=await fetch(editing?'/api/admin/evolution-edit':'/api/admin/evolution-create',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(values)});
        if(!response.ok)throw Error();cancel.onclick();await showRecords.onclick();
      }catch(_){status.textContent=tr('Record could not be saved. Check its fields and retry.');}finally{create.disabled=false;}};
      add('h2','Account data export',overview);
      add('p','Export includes account, discovery, feedback, recommendation, attempt, investigation signal and account administration metadata; browser-local projects and authentication provider data are separate.',overview);
      const exportUser=document.createElement('input');exportUser.maxLength=36;add('label','User ID',overview).append(exportUser);
      const exportKind=document.createElement('select');for(const [kind,label] of [['account','Account'],['discoveries','Discoveries'],['feedback','Feedback'],['recommendations','Recommendation metadata'],['attempts','Attempt metadata'],['signals','Investigation signals'],['administration','Account administration']]){const option=add('option',label,exportKind);option.value=kind;}overview.append(exportKind);
      const exportArea=add('div','',overview),exportButton=add('button','Load JSON page',overview);exportButton.type='button';exportButton.className='button quiet';let exportCursor=null,exportIdentity=null;
      exportButton.onclick=async()=>{exportButton.disabled=true;exportArea.replaceChildren();try{
        const identity=exportUser.value+'|'+exportKind.value;if(identity!==exportIdentity){exportCursor=null;exportIdentity=identity;}
        const response=await fetch('/api/admin/account-export',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({user_id:exportUser.value,kind:exportKind.value,after_time:exportCursor?.after_time||null,after_user:exportCursor?.after_user||null})});
        if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.records))throw Error();
        const raw=JSON.stringify(result,null,2);add('pre',raw,exportArea);
        const download=add('button','Download JSON',exportArea);download.type='button';download.onclick=()=>{
          const url=URL.createObjectURL(new Blob([raw],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='whatnext-account-export.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
        if(result.next){const next=add('button','Next page',exportArea);next.type='button';next.onclick=()=>{exportCursor=result.next;return exportButton.onclick();};}
      }catch(_){status.textContent=tr('Export could not be loaded.');}finally{exportButton.disabled=false;}};
      add('h3','Independent export request',overview);
      add('p','The export covers application records available now and the shared-material inventory captured when this request began. Browser, authentication provider and external records are separate.',overview);
      add('p','Review every item and approve only material belonging to this subject. A blank excerpt records a justified omission.',overview);
      add('p','If new shared material appears, start a new export request.',overview);
      const requestInput=document.createElement('input');requestInput.maxLength=36;add('label','Export request ID',overview).append(requestInput);
      const startExport=add('button','Start export request',overview);startExport.type='button';
      const exportReviewArea=add('div','',overview),loadExportReview=add('button','Load export review',overview);loadExportReview.type='button';
      const exportPost=async(path,body)=>{const response=await fetch('/api/admin/'+path,{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});if(!response.ok)throw Error();return response.json();};
      startExport.onclick=async()=>{startExport.disabled=true;try{const result=await exportPost('export-start',{user_id:exportUser.value});requestInput.value=result.request_id;status.textContent=tr('Export request created.');await loadExportReview.onclick();}catch(_){status.textContent=tr('Export request could not be started. Confirm the account exists and no execution or erasure is active.');}finally{startExport.disabled=false;}};
      const disposalReason=document.createElement('textarea');disposalReason.maxLength=2000;add('label','Disposal reason',overview).append(disposalReason);
      const dispose=add('button','Dispose export request',overview);dispose.type='button';dispose.onclick=async()=>{
        if(!window.confirm(tr('Dispose this export request? It can no longer be reviewed or exported.')))return;dispose.disabled=true;try{
          await exportPost('export-dispose',{user_id:exportUser.value,request_id:requestInput.value,reason:disposalReason.value});
          exportReviewArea.replaceChildren();status.textContent=tr('Export request disposed.');
        }catch(_){status.textContent=tr('Export request could not be disposed.');}finally{dispose.disabled=false;}};
      let exportReviewCursor=null,exportReviewIdentity=null;
      loadExportReview.onclick=async()=>{loadExportReview.disabled=true;exportReviewArea.replaceChildren();try{
        const identity=exportUser.value+'|'+requestInput.value;if(identity!==exportReviewIdentity){exportReviewCursor=null;exportReviewIdentity=identity;}
        const base={user_id:exportUser.value,request_id:requestInput.value};
        const result=await exportPost('export-review',{...base,after_time:exportReviewCursor?.after_time||null,after_user:exportReviewCursor?.after_user||null,disclose:false});
        for(const entry of result.items){const section=add('section','',exportReviewArea),statuses={pending_review:'Export review pending',justified_omission:'Justified omission',reviewed_disclosure:'Reviewed disclosure'};
          add('p',tr(entry.kind==='case'?'Investigation case':'Evolution record')+' '+entry.item_id+' — '+tr(statuses[entry.status]||'Export review pending'),section);
          const inspect=add('button','Inspect export material',section);inspect.type='button';const textArea=add('div','',section);
          inspect.onclick=async()=>{inspect.disabled=true;textArea.replaceChildren();try{if(exportUser.value+'|'+requestInput.value!==identity)throw Error();const result=await exportPost('export-text',{...base,kind:entry.kind,id:entry.item_id});
            const labels={observation:'Observation',hypothesis:'Hypothesis',resolution:'Resolution',generalized_finding:'Generalized finding',affected_component:'Affected component',baseline_version:'Baseline version',candidate_version:'Candidate version',evaluation_criteria:'Evaluation criteria',experiment_outcome:'Experiment outcome',rollback_reference:'Rollback reference'};
            for(const [field,value] of Object.entries(result.fields)){if(value!==null){const block=add('p',labels[field]||field,textArea),raw=document.createElement('pre');raw.textContent=value;block.append(raw);}}
          }catch(_){status.textContent=tr('Export review could not be loaded or saved.');}finally{inspect.disabled=false;}};
          const reason=document.createElement('textarea');reason.maxLength=2000;add('label','Decision reason',section).append(reason);
          const reviewDate=document.createElement('input');reviewDate.type='date';add('label','Review date',section).append(reviewDate);
          const excerpt=document.createElement('textarea');excerpt.maxLength=4000;add('label','Approved excerpt (optional)',section).append(excerpt);
          const decide=add('button','Record export decision',section);decide.type='button';decide.onclick=async()=>{decide.disabled=true;try{if(exportUser.value+'|'+requestInput.value!==identity)throw Error();
            await exportPost('export-decide',{...base,kind:entry.kind,id:entry.item_id,rationale:reason.value,review_date:reviewDate.value,fingerprint:entry.fingerprint,excerpt:excerpt.value||null});await loadExportReview.onclick();
          }catch(_){status.textContent=tr('Export review could not be loaded or saved.');}finally{decide.disabled=false;}};
        }
        if(result.next){const next=add('button','Next page',exportReviewArea);next.type='button';next.onclick=()=>{exportReviewCursor=result.next;return loadExportReview.onclick();};}
      }catch(_){status.textContent=tr('Export review could not be loaded or saved.');}finally{loadExportReview.disabled=false;}};
      const generate=add('button','Generate complete JSON export',overview);generate.type='button';generate.onclick=async()=>{generate.disabled=true;try{
        const user=exportUser.value,request=requestInput.value,base={user_id:user,request_id:request};const data={user_id:user,request_id:request,records:{}};
        for(const kind of ['account','discoveries','feedback','recommendations','attempts','signals','administration']){let cursor=null;const records=[];do{
          const page=await exportPost('account-export',{user_id:user,kind,after_time:cursor?.after_time||null,after_user:cursor?.after_user||null});records.push(...page.records);cursor=page.next;
        }while(cursor);data.records[kind]=records;}
        let cursor=null;const reviewed=[];do{const page=await exportPost('export-review',{...base,after_time:cursor?.after_time||null,after_user:cursor?.after_user||null,disclose:true});reviewed.push(...page.items);cursor=page.next;}while(cursor);
        if(user!==exportUser.value||request!==requestInput.value)throw Error();data.records.privacy_review=reviewed;
        const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='whatnext-account-export.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
      }catch(_){status.textContent=tr('Export is incomplete or changed. Review all items and try again.');}finally{generate.disabled=false;}};
      add('h2','Account application data erasure',overview);
      add('p','After verifying the request, revoke access and remove application feedback and recommendation metadata in batches. Usage and audit records remain for quota and accounting. Authentication-provider data, browser-local data and investigation text require separate review.',overview);
      const eraseUser=document.createElement('input');eraseUser.maxLength=36;add('label','User ID',overview).append(eraseUser);
      window.NextwisePrivacy.mount({overview,eraseUser,add,tr,status});
      const erase=add('button','Erase account application data',overview);erase.type='button';erase.className='button quiet';
      erase.onclick=async()=>{if(!window.confirm(tr('Revoke this account and permanently erase its application data?')))return;erase.disabled=true;try{
        const response=await fetch('/api/admin/erase-account',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:eraseUser.value})});
        if(!response.ok)throw Error();const result=await response.json();
        const messages={more:'More feedback remains; repeat the operation.',pending_export:'An export request is still open; complete or dispose it before erasure.',pending_execution:'An execution is still active; retry after it ends or is reconciled.',pending_review:'Shared investigation material requires review; erasure is not complete.',pending_retention:'A retention hold prevents erasure.',completed:'Selected application data removed. Usage and other data sources still require review.'};
        if(!Object.hasOwn(messages,result.status)||!Number.isInteger(result.removed))throw Error();
        status.textContent=tr('Erasure batch removed: ')+result.removed+'. '+tr(messages[result.status]);
      }catch(_){status.textContent=tr('Account erasure failed.');}finally{erase.disabled=false;}};
      add('h3','Retention hold',overview);
      const holdDiscovery=document.createElement('input');holdDiscovery.maxLength=36;add('label','Discovery ID',overview).append(holdDiscovery);
      const holdCategory=document.createElement('select');for(const [value,label] of [['accounting','Accounting'],['security','Security'],['legal','Legal']]){const option=add('option',label,holdCategory);option.value=value;}overview.append(holdCategory);
      const holdReason=document.createElement('textarea');holdReason.maxLength=2000;add('label','Retention justification',overview).append(holdReason);
      const holdDate=document.createElement('input');holdDate.type='date';add('label','Review date',overview).append(holdDate);
      for(const [active,label] of [[true,'Add hold'],[false,'Release hold']]){const button=add('button',label,overview);button.type='button';button.onclick=async()=>{button.disabled=true;try{
        const response=await fetch('/api/admin/retention-hold',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({discovery_id:holdDiscovery.value,category:holdCategory.value,active,rationale:active?holdReason.value:null,review_date:active?holdDate.value:null})});
        if(!response.ok)throw Error();status.textContent=tr('Retention hold updated.');
      }catch(_){status.textContent=tr('Retention hold could not be changed.');}finally{button.disabled=false;}};}
      const holdArea=add('div','',overview),holdLoad=add('button','Load retention holds',overview);holdLoad.type='button';let holdCursor=null,holdIdentity=null;
      holdLoad.onclick=async()=>{holdLoad.disabled=true;holdArea.replaceChildren();try{
        if(holdIdentity!==eraseUser.value){holdCursor=null;holdIdentity=eraseUser.value;}
        const response=await fetch('/api/admin/retention-holds',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({user_id:holdIdentity,after_time:holdCursor?.after_time||null,after_user:holdCursor?.after_user||null})});
        if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.items))throw Error();
        for(const hold of result.items){const section=add('section','',holdArea);
          add('p',tr('Discovery ID')+': '+hold.discovery_id+' — '+tr(({accounting:'Accounting',security:'Security',legal:'Legal'})[hold.category])+' — '+tr(hold.released_at?'Released':'Active'),section);
          add('p',tr('Retention justification')+': '+hold.rationale,section);
          add('p',tr('Reviewer')+': '+hold.reviewer+' — '+tr('Review date')+': '+hold.review_date,section);}
        if(result.next){const next=add('button','Next page',holdArea);next.type='button';next.onclick=()=>{holdCursor=result.next;return holdLoad.onclick();};}
      }catch(_){status.textContent=tr('Retention hold could not be changed.');}finally{holdLoad.disabled=false;}};
      add('p','This only checks readiness. Deletion in Supabase requires a separate authorized owner action. Usage and audit data remain.',overview);
      const prepareAuth=add('button','Check readiness for Auth identity deletion',overview);prepareAuth.type='button';prepareAuth.className='button quiet';
      prepareAuth.onclick=async()=>{prepareAuth.disabled=true;try{
        const response=await fetch('/api/admin/prepare-auth-deletion',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:eraseUser.value})});
        if(!response.ok)throw Error();const result=await response.json();
        const messages={ready:'Auth identity may be deleted by the owner after separate authorization.',quota_period_active:'The current quota period or an execution is still active.',identity_absent:'The identity is absent. Retained data still requires review.',actor_review_required:'Historical administrator activity requires separate review.',unavailable:'Complete application erasure first.'};
        if(!Object.hasOwn(messages,result.status))throw Error();status.textContent=tr(messages[result.status]);
      }catch(_){status.textContent=tr('Auth deletion readiness could not be checked.');}finally{prepareAuth.disabled=false;}};
      add('h2','Feedback retention',overview);
      add('h3','Usage retention',overview);
      add('p','Up to ten eligible records are removed per operation. Active periods, unresolved usage, holds and review evidence are protected.',overview);
      const usageCleanup=add('button','Remove a batch of expired usage',overview);usageCleanup.type='button';usageCleanup.className='button quiet';
      usageCleanup.onclick=async()=>{if(!window.confirm(tr('Remove eligible usage older than 90 days?')))return;usageCleanup.disabled=true;try{
        const response=await fetch('/api/admin/expire-usage',{method:'POST',credentials:'same-origin',cache:'no-store'});if(!response.ok)throw Error();
        const result=await response.json();if(!Number.isInteger(result.removed))throw Error();status.textContent=tr('Expired usage removed: ')+result.removed;
      }catch(_){status.textContent=tr('Usage cleanup failed.');}finally{usageCleanup.disabled=false;}};
      add('p','This permanently removes up to 100 expired feedback events and their links. Discovery usage, accounts and investigation text remain. Repeat later to check for more.',overview);
      const cleanup=add('button','Remove a batch of feedback older than 90 days',overview);cleanup.type='button';cleanup.className='button quiet';
      cleanup.onclick=async()=>{if(!window.confirm(tr('Remove expired feedback?')))return;cleanup.disabled=true;try{
        const response=await fetch('/api/admin/expire-feedback',{method:'POST',credentials:'same-origin',cache:'no-store'});
        if(!response.ok)throw Error();const result=await response.json();if(!Number.isInteger(result.removed))throw Error();
        status.textContent=tr('Expired feedback removed: ')+result.removed;
      }catch(_){status.textContent=tr('Feedback cleanup failed.');}finally{cleanup.disabled=false;}};
      add('h2','Administrative audit',overview);
      const audit=add('div','',overview),showAudit=add('button','Load audit history',overview);showAudit.type='button';showAudit.className='button quiet';let auditCursor=null;
      showAudit.onclick=async()=>{showAudit.disabled=true;audit.replaceChildren();try{
        const response=await fetch('/api/admin/audit-page',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify(auditCursor||{after_time:null,after_user:null})});
        if(!response.ok)throw Error();const result=await response.json();if(!Array.isArray(result.audit))throw Error();
        add('p','Showing up to 100 records per page.',audit);
        for(const entry of result.audit){const item=add('div','',audit);row(item,'Time',entry.created_at);row(item,'Actor',entry.actor_id);row(item,'Target user',entry.target_user_id);row(item,'Action',auditAction(entry.action),true);row(item,'Details',JSON.stringify(entry.details));}
        if(result.next){const next=add('button','Next page',audit);next.type='button';next.onclick=()=>{auditCursor=result.next;return showAudit.onclick();};}
      }catch(_){status.textContent=tr('Audit history could not be loaded.');}finally{showAudit.disabled=false;}};
      row(overview,'Cases open or under review',data.open_investigations);shutdown.hidden=false;shutdown.disabled=!s.discovery_enabled;status.textContent=tr('Overview updated.');
    }catch(_){status.textContent=tr('Administration is unavailable. Sign in with the configured owner account and try again.');}
  }
  shutdown.onclick=async()=>{
    if(!window.confirm(tr('Stop new discovery stages? Already incurred charges cannot be cancelled.')))return;
    shutdown.disabled=true;
    try{const response=await fetch('/api/admin/shutdown',{method:'POST',credentials:'same-origin',cache:'no-store'});if(!response.ok)throw Error();await load();}
    catch(_){status.textContent=tr('Shutdown could not be confirmed. Refresh and retry.');shutdown.disabled=false;}
  };
  document.querySelector('#admin-refresh').onclick=load;load();
})();
