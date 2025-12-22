# Clerk Login - Application React

Interface de connexion pour le système de gestion de qualité de l'eau, intégrée avec Clerk Authentication.

## 🚀 Démarrage rapide

### Installation des dépendances

```bash
npm.cmd install
```

### Configuration

Le fichier `.env.local` contient déjà votre clé publique Clerk :
```
VITE_CLERK_PUBLISHABLE_KEY=pk_test_Z2FtZS1yb2Jpbi0xOS5jbGVyay5hY2NvdW50cy5kZXYk
```

### Démarrer le serveur de développement

```bash
npm.cmd run dev
```

L'application sera accessible sur : **http://localhost:5173**

## 📝 Fonctionnalités

- ✅ Connexion avec Clerk
- ✅ Inscription de nouveaux utilisateurs
- ✅ Affichage des informations utilisateur
- ✅ Déconnexion

## 🛠️ Technologies utilisées

- **React 19** - Bibliothèque UI
- **Vite** - Build tool
- **Clerk** - Authentification et gestion des utilisateurs

## 📦 Commandes disponibles

- `npm.cmd run dev` - Démarrer le serveur de développement
- `npm.cmd run build` - Construire pour la production
- `npm.cmd run preview` - Prévisualiser le build de production

## ⚠️ Note PowerShell

Sur Windows PowerShell, utilisez `npm.cmd` au lieu de `npm` pour éviter les problèmes d'exécution de scripts.

Si vous préférez utiliser `npm` directement, configurez PowerShell :

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## 🔗 Intégration avec le microservice

Cette application React peut être intégrée avec le microservice `clerk-auth` (port 8005) pour valider les tokens et récupérer les informations utilisateur.

Pour plus d'informations sur le microservice Clerk, consultez :
- `../water/services/clerk-auth/README.md`
- `../water/CLERK_QUICK_START.md`
