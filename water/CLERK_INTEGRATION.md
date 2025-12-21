# Guide d'Intégration Clerk

## 📋 État Actuel

L'authentification actuelle a été **supprimée** pour préparer l'intégration de Clerk.

## ✅ Ce qui a été fait

- ✅ Suppression de la page de connexion (`user_login()`, `admin_login()`)
- ✅ Suppression des vérifications d'authentification obligatoires
- ✅ Suppression des restrictions d'accès basées sur `admin_logged_in`
- ✅ Accès libre à toutes les pages (temporaire)
- ✅ Fonctions `check_user_login()` et `check_admin_login()` conservées mais retournent `True` par défaut

## 🔧 Intégration Clerk

### Étape 1: Installation

```bash
pip install streamlit-clerk
```

### Étape 2: Configuration

1. Créez un compte sur [Clerk](https://clerk.com)
2. Créez une nouvelle application
3. Récupérez votre clé API publique et secrète

### Étape 3: Variables d'environnement

Ajoutez dans votre fichier `.env`:

```env
CLERK_PUBLISHABLE_KEY=pk_test_...
CLERK_SECRET_KEY=sk_test_...
```

### Étape 4: Modification de `app.py`

#### 4.1 Imports

```python
import streamlit_clerk as st_clerk
```

#### 4.2 Initialisation (au début de `main()`)

```python
def main():
    # Initialiser Clerk
    st_clerk.init()
    
    # Vérifier l'authentification
    if not st_clerk.is_signed_in():
        st_clerk.sign_in()
        return
```

#### 4.3 Mise à jour des fonctions

```python
def check_user_login():
    """Vérifier si l'utilisateur est connecté (Clerk)"""
    return st_clerk.is_signed_in()

def check_admin_login():
    """Vérifier si l'utilisateur est admin (Clerk)"""
    if not st_clerk.is_signed_in():
        return False
    
    # Récupérer les métadonnées utilisateur
    user = st_clerk.get_user()
    # Vérifier si l'utilisateur a le rôle admin
    return user.get('public_metadata', {}).get('role') == 'admin'
```

#### 4.4 Affichage utilisateur dans la sidebar

```python
# Remplacer la section utilisateur dans la sidebar
if st_clerk.is_signed_in():
    user = st_clerk.get_user()
    st.sidebar.markdown(f"""
    <div style="background: linear-gradient(135deg, #2d865915 0%, #1e6b4715 100%); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; border-left: 3px solid #2d8659;">
        <p style="color: #2d8659; margin: 0; font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px;">Utilisateur Connecté</p>
        <p style="color: #718096; margin: 0.5rem 0 0 0; font-size: 0.85rem;">{user.get('primary_email_address', {}).get('email_address', 'N/A')}</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.sidebar.button("Déconnexion", use_container_width=True, type="secondary"):
        st_clerk.sign_out()
        st.rerun()
```

#### 4.5 Protection des pages Admin

```python
elif page == "Admin":
    # Vérifier les permissions avec Clerk
    if not check_admin_login():
        st.warning("Vous devez être connecté en tant qu'administrateur pour accéder à cette page.")
        if st.button("Retour à l'accueil"):
            st.session_state['current_page'] = "Home"
            st.rerun()
        return
    
    # Contenu de la page Admin...
```

### Étape 5: Configuration des rôles dans Clerk

1. Allez dans votre dashboard Clerk
2. Créez un rôle "admin" dans les métadonnées publiques
3. Assignez ce rôle aux utilisateurs administrateurs

## 📝 Notes

- Les fonctions `check_user_login()` et `check_admin_login()` sont déjà en place et retournent `True` par défaut
- Toutes les pages sont actuellement accessibles sans authentification
- Une fois Clerk intégré, ces fonctions devront être mises à jour pour utiliser `st_clerk`

## 🔗 Ressources

- [Documentation Streamlit Clerk](https://github.com/streamlit/streamlit-clerk)
- [Documentation Clerk](https://clerk.com/docs)
- [Exemples d'intégration](https://github.com/streamlit/streamlit-clerk/tree/main/examples)

## ⚠️ Important

**Avant de déployer en production:**
1. Intégrez Clerk complètement
2. Testez toutes les pages avec authentification
3. Configurez les rôles et permissions
4. Protégez les routes sensibles (Admin, etc.)

