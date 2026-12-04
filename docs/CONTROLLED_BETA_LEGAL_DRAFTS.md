# WhatNext Lens: bilingual beta legal drafts

**Draft for owner and legal review. Not approved or ready for publication.** Complete the bracketed fields, determine the legal bases and transfer safeguards, verify the actual provider contracts and configuration, and reconcile these texts with the finished export, deletion and retention procedures before enabling registration. A manual feedback cleanup exists; the proposed broader 90-day policy is not automatically enforced. These drafts do not certify legal compliance.

## Publication configuration

The packaged `/legal` page displays only the separately configured, complete bilingual content when `NEXTWISE_BETA_LEGAL_APPROVED=1` and `NEXTWISE_BETA_LEGAL_CONTENT` is valid JSON containing exactly `en` and `fr`, each with nonblank `privacy`, `terms` and `beta` strings. Each string is limited to 16,000 characters; content is rendered as text, not HTML. Missing, invalid or unapproved configuration displays an unavailable notice. Application registration cannot be opened through the owner API without the same complete configuration and explicit approval flag. Each admission attempt also rechecks this configuration: if approval or content becomes unavailable, existing admitted users can return, but new users are not queued and waiting users are not promoted. This application check does not control whether an external Auth provider creates an identity during OAuth; hosted signup settings require separate owner verification. The draft below is not copied into the public package. Setting either variable is a future authorized owner action after legal review; this document does not approve any text or authorize enabling registration.

## Privacy Policy — draft

### Controller and contact

WhatNext Lens by OriaLabs is operated by **[full legal name and address of controller]**. For privacy questions and requests, contact **[privacy contact and address]**. The applicable supervisory authority is **[identify authority and contact]**.

### Information and purposes

Google sign-in and Supabase Auth are intended to authenticate you using a verified identity. Supabase stores authentication information; the application uses the Supabase user identifier to manage admission and account isolation. The application stores admission status, discovery usage and limited diagnostic and provider-usage metadata to operate, secure and manage the beta. Optional structured feedback and any comment you choose to submit help the owner assess the product. Feedback is optional; do not include confidential or sensitive information in comments. Pseudonymous identifiers and feedback may still be personal data.

Your projects, imported document text, saved opportunities, notes and decisions are kept in your browser's local workspace. They do not automatically synchronize between devices. Anyone with access to the same browser profile may be able to read them; local storage is not encrypted private cloud storage. You can download or delete the local workspace using the workspace controls, and browser data removal may also erase it. A downloaded file contains private workspace data and should be stored securely. Account-specific storage reduces accidental cross-account display; it does not secure a shared browser profile.

When you initiate a discovery, necessary project context and clarification answers are sent to OpenAI to plan and assess research. Search queries derived from that context are sent to Tavily; do not submit information you cannot share with these providers. Public GitHub repository ingestion contacts GitHub and retrieves public repository information when requested. Project files are processed for extraction in the browser; the resulting context may be transmitted if you choose to run discovery. Vercel hosts the application and processes requests; Supabase provides authentication and the application database. Providers may process operational and security data under their applicable terms. The public demo uses synthetic material and does not run external research.

Discovery can also send a bounded history of prior opportunity titles, source links and decisions to OpenAI, together with search-result excerpts for assessment. The application asks the model not to include private project details or history in public queries, and blocks certain recognizable sensitive patterns before searching, but these measures cannot guarantee that every query is free of sensitive information. The OpenAI request sets `store: false`; that setting does not establish that all provider-side security or abuse-monitoring retention is absent.

Workspace decisions and progress are currently saved locally; the interface does not send those actions as feedback events. The server supports minimal structured events for remembering, exploring, dismissing, undoing a dismissal and explicit progress against registered discoveries and recommendations, but any collection through a future interface requires an applicable privacy basis and disclosure. Such actions are not proof that a recommendation was effective. The owner can review submitted feedback in aggregate with response and missing-response counts; participants who respond do not represent all users. Private workspace notes are not collected as interaction events. No separate advertising or third-party analytics tracking is implemented in this beta package.

Tavily may use third-party search indexes when its own index cannot return the requested content. Do not include sensitive information in project context or search queries. The operator must complete and verify the query safeguards and applicable provider terms before launch.

**Legal bases:** [owner/legal reviewer must specify the applicable basis for authentication, service operation, security, usage accounting and optional feedback, including any balancing test or consent mechanism required]. Do not treat this draft as a determination of lawful basis.

### Retention, rights and transfers

Account information is intended to be kept while access is maintained. The proposed beta policy is to retain usage and structured feedback for 90 days after collection. An owner-operated cleanup can remove feedback older than 90 days in batches, but it is not scheduled and does not remove usage records. Cleanup and account deletion are not yet fully implemented. Some limited records may need to be retained for quota integrity, security or other justified obligations; their scope and duration require approval. Provider-side retention and backups are governed by the relevant service configuration and terms and must be confirmed before launch. Generalized findings should not identify individuals, but pseudonymization alone is not anonymization.

You may request access, correction, export or deletion and exercise other rights available under applicable law by contacting **[privacy contact]**. The owner must verify the requester and explain any applicable limits or retention. Browser-local project data must also be managed on the device where it is stored. The current owner export covers selected account, discovery, feedback, recommendation, attempt, investigation-signal and account-administration records; it excludes shared case text and some operational security metadata pending review. Authentication-provider data and local projects require separate procedures. Full deletion and retention procedures must be completed before launch.

Providers and their subprocessors may process data outside your country. **[Identify actual regions, recipients, applicable transfer mechanisms and how to obtain information about safeguards.]** A selected database region does not establish that every operational record stays there. You may complain to **[competent supervisory authority]**, subject to applicable law.

## Politique de confidentialité — projet

### Responsable et contact

WhatNext Lens par OriaLabs est exploité par **[nom légal complet et adresse du responsable]**. Pour toute question ou demande relative aux données personnelles : **[contact et adresse]**. Autorité de contrôle compétente : **[autorité et coordonnées]**.

### Données et finalités

La connexion Google et Supabase Auth servent à authentifier une identité vérifiée. Supabase conserve les informations d'authentification ; l'application utilise l'identifiant Supabase pour gérer l'admission et l'isolation des comptes. Elle conserve le statut d'admission, l'utilisation des recherches et des métadonnées limitées de diagnostic et d'utilisation des fournisseurs pour exploiter, sécuriser et gérer la bêta. Les évaluations structurées facultatives et les commentaires que vous choisissez d'envoyer aident le responsable à évaluer le produit. Les avis sont facultatifs ; n'y incluez pas d'informations confidentielles ou sensibles. Les identifiants pseudonymisés et les avis peuvent rester des données personnelles.

Vos projets, textes extraits de documents, opportunités enregistrées, notes et décisions restent dans l'espace local du navigateur. Ils ne sont pas automatiquement synchronisés entre appareils. Toute personne ayant accès au même profil de navigateur peut les lire ; le stockage local n'est pas un stockage cloud privé chiffré. Vous pouvez télécharger ou supprimer l'espace local avec les commandes prévues ; l'effacement des données du navigateur peut également le supprimer. Le fichier téléchargé contient des données privées et doit être conservé en lieu sûr. La séparation par compte limite l'affichage accidentel entre comptes, mais ne sécurise pas un profil partagé.

Lorsque vous lancez une recherche, le contexte nécessaire du projet et vos réponses de clarification sont transmis à OpenAI pour planifier et évaluer la recherche. Les requêtes de recherche dérivées de ce contexte sont envoyées à Tavily ; ne soumettez pas d'informations que vous ne pouvez pas partager avec ces fournisseurs. À votre demande, l'import d'un dépôt GitHub public contacte GitHub et récupère des informations publiques. Les fichiers de projet sont traités dans le navigateur pour extraction ; le contexte obtenu peut être transmis si vous lancez une recherche. Vercel héberge l'application et traite les requêtes ; Supabase fournit l'authentification et la base de données. Les fournisseurs peuvent traiter des données techniques et de sécurité selon leurs conditions applicables. La démonstration publique utilise des données synthétiques et ne lance pas de recherche externe.

Une recherche peut également transmettre à OpenAI un historique limité des titres de pistes, liens de sources et décisions antérieures, ainsi que des extraits de résultats pour évaluation. L'application demande au modèle de ne pas inclure les détails privés du projet ou l'historique dans les requêtes publiques et bloque certains motifs sensibles reconnaissables avant la recherche, sans pouvoir garantir qu'aucune requête ne contient d'information sensible. La requête OpenAI utilise `store: false` ; ce réglage ne signifie pas que toute conservation de sécurité ou de surveillance des abus chez le fournisseur est absente.

Les décisions et l'avancement dans l'espace de travail sont actuellement enregistrés localement ; l'interface ne les transmet pas comme événements d'avis. Le serveur accepte des événements structurés minimaux pour mémoriser, explorer, écarter, annuler un rejet et signaler explicitement l'avancement, en lien avec des recherches et recommandations enregistrées, mais toute collecte par une future interface nécessite une base juridique et une information appropriées. Ces actions ne prouvent pas l'efficacité d'une recommandation. Le responsable peut consulter les avis transmis sous forme agrégée, avec le nombre de réponses et de réponses manquantes ; les participants qui répondent ne représentent pas tous les utilisateurs. Les notes privées ne sont pas collectées comme événements d'interaction. Ce paquet bêta ne met pas en œuvre de suivi publicitaire ni d'analyse tierce distincte.

Tavily peut utiliser des index de recherche tiers lorsque son propre index ne fournit pas le contenu demandé. N'incluez pas d'informations sensibles dans le contexte du projet ou les requêtes de recherche. L'exploitant doit achever et vérifier les protections des requêtes et les conditions applicables avant le lancement.

**Bases juridiques :** [le responsable et son conseil doivent déterminer la base applicable à l'authentification, au fonctionnement, à la sécurité, au suivi d'utilisation et aux avis facultatifs, ainsi que toute mise en balance ou tout consentement requis]. Ce projet ne constitue pas une détermination de base juridique.

### Conservation, droits et transferts

Les données de compte doivent être conservées pendant le maintien de l'accès. La politique proposée pour la bêta prévoit 90 jours après collecte pour l'utilisation et les avis structurés. Le responsable peut supprimer les avis de plus de 90 jours par lots au moyen d'un outil manuel ; cette opération n'est pas planifiée et ne supprime pas les données d'utilisation. Le nettoyage et la suppression du compte ne sont pas encore entièrement mis en œuvre. Certains enregistrements limités peuvent devoir être conservés pour l'intégrité des quotas, la sécurité ou d'autres obligations justifiées ; leur portée et leur durée doivent être approuvées. La conservation et les sauvegardes chez les fournisseurs dépendent de leur configuration et de leurs conditions, à confirmer avant le lancement. Les conclusions généralisées ne devraient pas identifier les personnes, mais la pseudonymisation ne suffit pas à anonymiser les données.

Vous pouvez demander l'accès, la rectification, l'export ou la suppression et exercer les autres droits prévus par le droit applicable auprès de **[contact]**. Le responsable doit vérifier l'identité du demandeur et expliquer les limites ou conservations applicables. Les données locales du navigateur doivent aussi être gérées sur l'appareil concerné. L'export actuel du responsable couvre certains enregistrements du compte, des recherches, des avis, des recommandations, des tentatives, des signaux d'investigation et de l'administration du compte ; les textes de dossiers partagés et certaines métadonnées de sécurité opérationnelle en sont exclus en attendant leur examen. Les données du fournisseur d'authentification et les projets locaux nécessitent des procédures distinctes. Les procédures complètes de suppression et de conservation doivent être achevées avant le lancement.

Les fournisseurs et leurs sous-traitants peuvent traiter des données hors de votre pays. **[Préciser les régions et destinataires effectifs, les mécanismes de transfert applicables et le moyen d'obtenir les garanties.]** Le choix d'une région de base de données ne garantit pas que toutes les données d'exploitation y restent. Vous pouvez saisir **[autorité de contrôle compétente]**, selon le droit applicable.

## Terms of Use — draft

WhatNext Lens is an experimental research aid provided by **[legal operator]** under **[applicable governing law and mandatory consumer-rights review]**. You must be authorized to submit the information you provide and use the service lawfully. Do not upload secrets, sensitive personal information or material you cannot share with the providers identified in the Privacy Policy. Do not attempt to bypass access controls, quotas or security protections.

Outputs can be incomplete, inaccurate, outdated or unsuitable for your situation. Check sources and obtain appropriate independent advice before acting; a source quotation match does not establish that the source is true. You remain responsible for your decisions and for local copies of your work. The beta may be changed, interrupted or withdrawn. Access and usage allowances are limited and may change; an account does not guarantee admission. **[Owner and counsel: complete availability, liability, termination and applicable-law provisions without removing mandatory rights.]**

Contact: **[operator contact]**. Effective date: **[date after approval]**.

## Conditions d'utilisation — projet

WhatNext Lens est un outil expérimental d'aide à la recherche fourni par **[exploitant légal]**, soumis à **[droit applicable et examen des droits impératifs des consommateurs]**. Vous devez être autorisé à soumettre les informations fournies et utiliser le service légalement. Ne transmettez pas de secrets, de données personnelles sensibles ou de documents que vous ne pouvez pas partager avec les fournisseurs indiqués dans la politique de confidentialité. Ne cherchez pas à contourner les contrôles d'accès, les quotas ou les protections de sécurité.

Les résultats peuvent être incomplets, inexacts, périmés ou inadaptés à votre situation. Vérifiez les sources et obtenez un conseil indépendant approprié avant toute décision ; la correspondance d'une citation ne prouve pas la véracité de sa source. Vous restez responsable de vos décisions et des copies locales de votre travail. La bêta peut être modifiée, interrompue ou retirée. L'accès et les quotas sont limités et peuvent changer ; un compte ne garantit pas l'admission. **[Responsable et conseil : compléter les dispositions de disponibilité, responsabilité, résiliation et droit applicable sans écarter les droits impératifs.]**

Contact : **[contact de l'exploitant]**. Date d'effet : **[date après approbation]**.

## Beta Notice — draft

This is a limited experimental beta. Admission and discovery depend on available capacity and owner-configured limits. Discoveries may fail, require clarification, or return fewer than three opportunities. A lost response is not automatically replayed. Saved workspace data stays in this browser and can be lost when browser data is cleared. Feedback is optional. Do not rely on the service for urgent or consequential decisions. Report issues to **[support contact]**.

## Informations relatives à la bêta — projet

Il s'agit d'une bêta expérimentale limitée. L'admission et les recherches dépendent de la capacité disponible et des limites fixées par le responsable. Une recherche peut échouer, demander une clarification ou proposer moins de trois pistes. Une réponse perdue n'est pas automatiquement relancée. L'espace enregistré reste dans ce navigateur et peut disparaître si ses données sont effacées. Les avis sont facultatifs. Ne vous appuyez pas sur le service pour des décisions urgentes ou importantes. Signalez les problèmes à **[contact d'assistance]**.

## Provider and release review references

Draft reconciliation, 4 December 2026: the disclosures above were checked against the packaged beta paths below. This is a technical inventory, not legal approval or verification of any particular provider account. Reconcile again whenever these flows change.

| Flow or required disclosure | Implementation or draft reference |
|---|---|
| Controller, contacts, rights, lawful bases, transfers and terms | Both language drafts contain explicit owner/legal placeholders; the actual decisions remain open. |
| Google identity, admission, local workspace and account separation | `beta_identity.py`, `beta_auth.py`, `bootstrap.js` and `online.js`; both privacy drafts describe these and the shared-browser limitation. |
| PDF/TXT extraction, GitHub import and discovery transmissions | `project.js`, `online.js`, `github_ingestion.py` and `online.py`; both privacy drafts describe local extraction, GitHub, model context and history, search queries and excerpts. |
| Feedback, interaction events and aggregate reporting | `online.js`, migration 003 and migration 008; drafts distinguish submitted optional feedback from locally stored actions and future event collection. |
| Local and owner export, erasure and retention | `online.js`, `bootstrap.js`, migrations 022–025 and 035, and `CONTROLLED_BETA_PRIVACY_OPERATIONS.md`; drafts identify current scope and outstanding procedures. |
| Availability, access limits, AI limitations and beta notice | The terms and beta notices in both languages; `beta_workflow.py` and the admission and quota migrations implement the described limits. |
| Publication and consent | `legal.js`, `online_api.py` and migration 036 gate public legal text and admission. No legal approval, blanket consent or third-party analytics is introduced by this draft. |

The provider pages below were reviewed on 4 December 2026 for the draft, including the current OpenAI data-controls page, Supabase DPA, Tavily privacy policy and Vercel legal hub. Public documentation does not establish the terms, regional settings, retention or subprocessors of the eventual configured accounts. The owner must verify those before release.

- [Supabase data processing addendum](https://supabase.com/legal/customer-resources/data-processing-addendum) and [data residency and transfers](https://supabase.com/legal/privacy-resources/data-residency-and-transfers-faq): verify the applicable agreement, region and subprocessors; operational data may be processed elsewhere.
- [OpenAI data processing addendum](https://openai.com/policies/data-processing-addendum/) and [API data controls](https://developers.openai.com/api/docs/guides/your-data): verify the actual account's terms and retention settings; do not assume optional controls are enabled.
- [Vercel legal hub](https://vercel.com/legal): verify the applicable hosting terms, DPA and subprocessors for the selected plan.
- [Tavily contracting information](https://help.tavily.com/articles/3473422950-governing-terms-contracting-permissions): obtain and review the applicable privacy terms, data processing agreement, retention and subprocessor list for the actual account. These have not been independently established by this draft.
- [Google OAuth policies](https://developers.google.com/identity/protocols/oauth2/policies): verify consent-screen and identity disclosures for the configured application.
