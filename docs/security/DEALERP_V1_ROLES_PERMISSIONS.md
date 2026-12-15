# DealERP V1 — Rôles, profils et permissions

## 1. Principe d'architecture

DealERP utilise ERPNext comme socle ERP.

Les rôles ERPNext natifs sont réutilisés autant que possible.

DealERP ajoute uniquement les permissions nécessaires sur ses propres DocTypes.

Les Workspaces servent à organiser le menu et l'expérience utilisateur.

Les permissions DocType et User Permissions assurent la sécurité réelle des données.

---

# 2. Profils fonctionnels

## DealERP Commercial

Rôles ERPNext :

- Sales User
- Stock User

Objectif :

- gérer le cycle commercial ;
- consulter les dossiers liés à son activité ;
- consulter les expéditions/prestations nécessaires au suivi client.

---

## DealERP Responsable Commercial

Rôles ERPNext :

- Sales User
- Sales Manager
- Stock User

Objectif :

- supervision commerciale ;
- accès élargi aux données commerciales ;
- consultation du portefeuille.

---

## DealERP Exploitation

Rôles ERPNext :

- Delivery User

Objectif :

- créer et suivre les dossiers ;
- gérer les expéditions ;
- gérer les prestations ;
- suivre les tâches opérationnelles.

---

## DealERP Responsable Exploitation

Rôles ERPNext :

- Delivery User
- Delivery Manager

Objectif :

- supervision de l'exploitation ;
- accès aux dossiers de l'équipe ;
- gestion des expéditions et prestations ;
- supervision des référentiels opérationnels.

---

## DealERP Comptabilité

Rôles ERPNext :

- Accounts User

Objectif :

- consultation des dossiers ;
- consultation des données financières ;
- gestion des opérations comptables ERPNext selon les permissions natives.

---

## DealERP Responsable Comptabilité

Rôles ERPNext :

- Accounts User
- Accounts Manager

Objectif :

- supervision comptable ;
- facturation ;
- paiements ;
- suivi financier.

---

## DealERP Direction

Rôles ERPNext :

- Report Manager
- Analytics

Objectif :

- pilotage ;
- consultation transverse ;
- rapports ;
- KPI ;
- supervision financière.

Ne pas attribuer System Manager à la Direction.

---

## DealERP Administrateur

Rôle ERPNext :

- System Manager

Objectif :

- administration complète ERPNext et DealERP ;
- gestion des utilisateurs ;
- gestion des Role Profiles ;
- gestion des permissions ;
- configuration.

---

# 3. DocTypes DealERP

- Dossier
- Expedition
- Prestation
- Expedition Expense
- Prestation Type
- Prestation Type Task
- Type de dossier
- Type operation
- Type de transit
- Mode Transport
- Port

---

# 4. Principes de permissions

## Dossier

Commercial :
- Read
- Create
- Write

Exploitation :
- Read
- Create
- Write

Responsable Exploitation :
- Read
- Create
- Write
- Delete
- Report

Comptabilité :
- Read
- Report

Direction :
- Read
- Report

Administrateur :
- Full access

---

## Expedition

Exploitation :
- Read
- Create
- Write

Responsable Exploitation :
- Read
- Create
- Write
- Delete
- Report

Comptabilité :
- Read

Direction :
- Read
- Report

Administrateur :
- Full access

---

## Prestation

Exploitation :
- Read
- Create
- Write

Responsable Exploitation :
- Read
- Create
- Write
- Delete
- Report

Comptabilité :
- Read

Direction :
- Read
- Report

Administrateur :
- Full access

---

## Expedition Expense

Exploitation :
- Read
- Create
- Write

Responsable Exploitation :
- Read
- Create
- Write
- Delete
- Report

Comptabilité :
- Read
- Report

Direction :
- Read
- Report

Administrateur :
- Full access

---

# 5. Référentiels

Les DocTypes suivants sont des référentiels :

- Prestation Type
- Prestation Type Task
- Type de dossier
- Type operation
- Type de transit
- Mode Transport
- Port

Principe :

Les utilisateurs opérationnels les consultent.

Les responsables peuvent les administrer selon leur périmètre.

Les utilisateurs comptables et commerciaux ont principalement un accès en lecture lorsque nécessaire.

L'administration complète reste réservée à System Manager.

---

# 6. Périmètre des données

Le rôle ne suffit pas à déterminer quels dossiers un utilisateur peut consulter.

Il faut distinguer :

1. permission sur le DocType ;
2. périmètre des documents ;
3. visibilité dans le Workspace.

Le champ actuel :

`Dossier.owner_user`

correspond au responsable du dossier.

Il pourra servir de base au périmètre des exploitants.

Les dossiers historiques dont `owner_user` est vide devront être traités explicitement.

---

# 7. Direction

La Direction ne reçoit pas System Manager.

Elle reçoit uniquement les droits nécessaires au :

- pilotage ;
- reporting ;
- suivi financier ;
- suivi opérationnel.

---

# 8. Administration

Le compte administrateur est responsable de l'attribution des profils aux utilisateurs.

Les utilisateurs métier ne doivent pas pouvoir modifier leurs propres permissions.

---

# 9. Workspaces V1

## DealERP — Accueil

Vue générale et accès aux fonctions autorisées.

## DealERP — Commercial

Fonctions commerciales ERPNext + accès DealERP nécessaires.

## DealERP — Exploitation

- Dossiers
- Expéditions
- Prestations
- Tâches
- Référentiels opérationnels

## DealERP — Comptabilité

- Factures
- Paiements
- Suivi financier
- Données financières des dossiers

## DealERP — Direction

- KPI
- Rapports
- Pilotage
- Suivi financier

## DealERP — Administration

- Utilisateurs
- Role Profiles
- Permissions
- Paramétrage

---

# 10. Règle fondamentale

DealERP ne doit pas reproduire les fonctionnalités déjà fournies par ERPNext.

ERPNext reste le moteur :

- CRM
- ventes
- achats
- comptabilité
- paiements
- stock
- utilisateurs
- permissions
- reporting

DealERP apporte principalement :

- Dossiers
- Expéditions
- Prestations
- logique métier logistique
- consolidation financière DealERP
- pilotage spécifique

---

# 11. État

Document de référence V1.

Avant production :

- permissions à appliquer ;
- User Permissions à définir ;
- Workspaces à finaliser ;
- dashboards custom à consolider ;
- tests par profil obligatoires.
