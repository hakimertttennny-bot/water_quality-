#!/usr/bin/env python3
"""
Serveur Python pour l'authentification Clerk
Lance un serveur HTTP local qui affiche un formulaire de connexion Clerk
"""

import http.server
import socketserver
import os
import sys
import json
from urllib.parse import urlparse, parse_qs, quote
from pathlib import Path

# Configuration
PORT = 8080
STREAMLIT_URL = "http://localhost:8501"

# Clé publique Clerk
CLERK_PUBLISHABLE_KEY = os.getenv("CLERK_PUBLISHABLE_KEY", "pk_test_Z2FtZS1yb2Jpbi0xOS5jbGVyay5hY2NvdW50cy5kZXYk")

# Vérifier que la clé est bien définie
if not CLERK_PUBLISHABLE_KEY or CLERK_PUBLISHABLE_KEY.startswith("pk_"):
    # La clé est correcte
    pass
else:
    print(f"⚠️ Attention: Clé publique Clerk peut être invalide: {CLERK_PUBLISHABLE_KEY[:30]}...")

# HTML du formulaire de connexion
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Connexion - Water Quality Prediction</title>
    <script>
        // Charger Clerk.js: d'abord depuis le fichier local, sinon depuis le CDN
        (function() {
            const script = document.createElement('script');
            script.src = '/clerk.browser.js';
            script.async = true;
            script.onerror = function() {
                // Si le fichier local ne charge pas, utiliser le CDN
                console.log('⚠️ Fichier local non trouvé, utilisation du CDN');
                const cdnScript = document.createElement('script');
                cdnScript.src = 'https://cdn.jsdelivr.net/npm/@clerk/clerk-js@latest/dist/clerk.browser.js';
                cdnScript.async = true;
                document.head.appendChild(cdnScript);
            };
            document.head.appendChild(script);
        })();
    </script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #f0f7f4 0%, #e2e8f0 100%);
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            background: white;
            border-radius: 16px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            padding: 3rem;
            max-width: 450px;
            width: 100%;
            text-align: center;
        }
        
        h1 {
            color: #2d3748;
            font-size: 2rem;
            margin-bottom: 0.5rem;
            font-weight: 600;
        }
        
        .subtitle {
            color: #718096;
            font-size: 1rem;
            margin-bottom: 2rem;
        }
        
        #clerk-sign-in {
            margin: 2rem 0;
            min-height: 400px;
            display: flex;
            justify-content: center;
            align-items: flex-start;
        }
        
        .loading {
            color: #2d8659;
            margin-top: 2rem;
            display: none;
        }
        
        .error {
            color: #dc2626;
            background: #fee2e2;
            padding: 1rem;
            border-radius: 8px;
            margin-top: 1rem;
            display: none;
        }
        
        .info {
            color: #4a5568;
            background: #e6fffa;
            padding: 1rem;
            border-radius: 8px;
            margin-top: 1rem;
            font-size: 14px;
            line-height: 1.6;
        }
        
        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #667eea;
            border-radius: 50%;
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            margin: 20px auto;
            display: none;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Water Quality Prediction</h1>
        <p class="subtitle">Connectez-vous pour accéder à l'application</p>
        
        <div id="clerk-sign-in">
            <div class="spinner" id="spinner"></div>
            <div id="loading" class="loading">Chargement du formulaire Clerk...</div>
        </div>
        
        <div id="error" class="error"></div>
        <div id="info" class="info" style="display: none;">
            Si le formulaire ne s'affiche pas, vérifiez votre connexion internet et rafraîchissez la page.
        </div>
    </div>

    <script>
        // Configuration
        const CLERK_PUBLISHABLE_KEY = __CLERK_PUBLISHABLE_KEY__;
        const STREAMLIT_URL = __STREAMLIT_URL__;
        const CURRENT_URL = window.location.origin + window.location.pathname;
        
        console.log('🔍 Configuration:');
        console.log('  - Clerk Key (type):', typeof CLERK_PUBLISHABLE_KEY);
        console.log('  - Clerk Key (value):', CLERK_PUBLISHABLE_KEY);
        console.log('  - Streamlit URL:', STREAMLIT_URL);
        console.log('  - Current URL:', CURRENT_URL);
        
        // Initialiser Clerk
        let clerk = null;
        
        async function initClerk() {
            try {
                const spinner = document.getElementById('spinner');
                const loading = document.getElementById('loading');
                const errorDiv = document.getElementById('error');
                const infoDiv = document.getElementById('info');
                const signInDiv = document.getElementById('clerk-sign-in');
                
                spinner.style.display = 'block';
                loading.style.display = 'block';
                loading.textContent = 'Initialisation de Clerk...';
                
                // Vérifier si Clerk est disponible (attendre que le script se charge)
                let waitCount = 0;
                while (typeof window.Clerk === 'undefined' && waitCount < 50) {
                    await new Promise(resolve => setTimeout(resolve, 100));
                    waitCount++;
                }
                
                if (typeof window.Clerk === 'undefined') {
                    throw new Error('Clerk.js n\'a pas pu être chargé. Vérifiez votre connexion internet.');
                }
                
                console.log('✅ Clerk.js chargé');
                
                // Vérifier que la clé est correcte AVANT de l'utiliser
                console.log('🔍 Vérification de la clé:');
                console.log('  - Type:', typeof CLERK_PUBLISHABLE_KEY);
                console.log('  - Valeur complète:', CLERK_PUBLISHABLE_KEY);
                console.log('  - Longueur:', CLERK_PUBLISHABLE_KEY ? CLERK_PUBLISHABLE_KEY.length : 0);
                
                if (!CLERK_PUBLISHABLE_KEY) {
                    console.error('❌ ERREUR: CLERK_PUBLISHABLE_KEY est vide ou undefined');
                    throw new Error('Clé publique Clerk non définie');
                }
                
                if (CLERK_PUBLISHABLE_KEY === '__CLERK_PUBLISHABLE_KEY__') {
                    console.error('❌ ERREUR: Le placeholder n\'a pas été remplacé!');
                    throw new Error('Le placeholder __CLERK_PUBLISHABLE_KEY__ n\'a pas été remplacé par la clé réelle');
                }
                
                if (CLERK_PUBLISHABLE_KEY.length < 10) {
                    console.error('❌ ERREUR: Clé trop courte:', CLERK_PUBLISHABLE_KEY);
                    throw new Error('Clé publique Clerk invalide (trop courte)');
                }
                
                if (!CLERK_PUBLISHABLE_KEY.startsWith('pk_')) {
                    console.error('❌ ERREUR: Clé ne commence pas par pk_:', CLERK_PUBLISHABLE_KEY.substring(0, 10));
                    throw new Error('Clé publique Clerk invalide (doit commencer par pk_)');
                }
                
                console.log('✅ Clé publique Clerk valide:', CLERK_PUBLISHABLE_KEY.substring(0, 30) + '...');
                
                // Initialiser Clerk avec la clé
                console.log('🔄 Initialisation de Clerk...');
                clerk = new window.Clerk(CLERK_PUBLISHABLE_KEY);
                await clerk.load();
                
                console.log('✅ Clerk initialisé');
                
                // Vérifier si l'utilisateur est déjà connecté
                if (clerk.user) {
                    console.log('✅ Utilisateur déjà connecté');
                    await redirectToStreamlit();
                    return;
                }
                
                // Vérifier si on revient d'une connexion (dans le hash ou query params)
                const urlParams = new URLSearchParams(window.location.search);
                const hash = window.location.hash;
                
                if (hash.includes('__clerk') || urlParams.has('__clerk_redirect_url')) {
                    console.log('🔄 Détection de callback Clerk');
                    // Attendre que Clerk traite le callback
                    setTimeout(async () => {
                        if (clerk && clerk.user) {
                            await redirectToStreamlit();
                        }
                    }, 1000);
                    return;
                }
                
                // Monter le composant Sign In
                loading.textContent = 'Chargement du formulaire de connexion...';
                
                try {
                    if (clerk.mountSignIn) {
                        await clerk.mountSignIn(signInDiv, {
                            redirectUrl: STREAMLIT_URL,
                            routing: 'hash'
                        });
                        console.log('✅ Formulaire Clerk monté avec mountSignIn');
                    } else if (clerk.client && clerk.client.signIn) {
                        clerk.client.signIn.mount(signInDiv);
                        console.log('✅ Formulaire Clerk monté avec client.signIn.mount');
                    } else {
                        throw new Error('Méthode de montage non disponible');
                    }
                    
                    spinner.style.display = 'none';
                    loading.style.display = 'none';
                    
                    // Écouter les événements de connexion
                    clerk.addListener(async (event) => {
                        console.log('📢 Événement Clerk:', event.type);
                        if (event.type === 'session:created' || event.type === 'user:created') {
                            await redirectToStreamlit();
                        }
                    });
                    
                } catch (mountError) {
                    console.error('❌ Erreur lors du montage:', mountError);
                    throw mountError;
                }
                
            } catch (error) {
                console.error('❌ Erreur initialisation Clerk:', error);
                const spinner = document.getElementById('spinner');
                const loading = document.getElementById('loading');
                const errorDiv = document.getElementById('error');
                const infoDiv = document.getElementById('info');
                const signInDiv = document.getElementById('clerk-sign-in');
                
                spinner.style.display = 'none';
                loading.style.display = 'none';
                errorDiv.style.display = 'block';
                errorDiv.innerHTML = 
                    '<strong>Erreur:</strong> ' + error.message + '<br>' +
                    '<small>Vérifiez que votre clé publique Clerk est correcte.</small>';
                infoDiv.style.display = 'block';
                
                // Créer un bouton de fallback
                signInDiv.innerHTML = 
                    '<button onclick="window.location.reload()" ' +
                    'style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); ' +
                    'color: white; padding: 16px 32px; border: none; ' +
                    'border-radius: 10px; font-size: 18px; cursor: pointer; ' +
                    'font-weight: 600; box-shadow: 0 4px 15px rgba(0,0,0,0.2);">' +
                    '🔄 Réessayer' +
                    '</button>';
            }
        }
        
        // Fonction pour rediriger vers Streamlit avec le token
        async function redirectToStreamlit() {
            try {
                const loading = document.getElementById('loading');
                const spinner = document.getElementById('spinner');
                
                loading.style.display = 'block';
                loading.textContent = 'Connexion réussie ! Redirection vers l\'application...';
                spinner.style.display = 'block';
                
                if (clerk && clerk.session) {
                    const session = await clerk.session;
                    if (session) {
                        const token = await session.getToken();
                        const redirectUrl = STREAMLIT_URL + '?__clerk_token=' + encodeURIComponent(token);
                        console.log('✅ Token obtenu, redirection vers Streamlit');
                        window.location.href = redirectUrl;
                        return;
                    }
                }
                
                // Fallback: rediriger sans token (Streamlit vérifiera la session)
                console.log('⚠️ Token non disponible, redirection simple');
                window.location.href = STREAMLIT_URL;
                
            } catch (error) {
                console.error('❌ Erreur lors de la redirection:', error);
                const errorDiv = document.getElementById('error');
                errorDiv.style.display = 'block';
                errorDiv.textContent = 'Erreur lors de la redirection: ' + error.message;
            }
        }
        
        // Initialiser au chargement
        window.addEventListener('DOMContentLoaded', function() {
            console.log('📄 DOM chargé, initialisation de Clerk...');
            initClerk();
        });
        
        // Si le script Clerk se charge après le DOMContentLoaded
        if (document.readyState === 'loading') {
            window.addEventListener('DOMContentLoaded', initClerk);
        } else {
            // DOM déjà chargé
            setTimeout(initClerk, 500);
        }
    </script>
</body>
</html>
"""


class ClerkAuthHandler(http.server.SimpleHTTPRequestHandler):
    """Gestionnaire HTTP pour servir le formulaire de connexion Clerk"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Gérer les requêtes GET"""
        parsed_path = urlparse(self.path)
        
        # Servir la page HTML principale
        if parsed_path.path == '/' or parsed_path.path == '/index.html' or parsed_path.path == '':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.end_headers()
            
            # Remplacer les variables dans le template (échapper correctement pour JSON/JavaScript)
            # Utiliser json.dumps pour échapper correctement les chaînes (gère les caractères spéciaux comme $)
            escaped_key = json.dumps(CLERK_PUBLISHABLE_KEY)
            escaped_url = json.dumps(STREAMLIT_URL)
            
            # Debug: afficher les valeurs
            print(f"[DEBUG] Clé publique: {CLERK_PUBLISHABLE_KEY[:30]}...")
            print(f"[DEBUG] Clé échappée: {escaped_key}")
            print(f"[DEBUG] URL échappée: {escaped_url}")
            
            html = HTML_TEMPLATE.replace('__CLERK_PUBLISHABLE_KEY__', escaped_key)
            html = html.replace('__STREAMLIT_URL__', escaped_url)
            
            # Vérifier que le remplacement a fonctionné
            if '__CLERK_PUBLISHABLE_KEY__' in html:
                print("[ERREUR] Le placeholder __CLERK_PUBLISHABLE_KEY__ n'a pas été remplacé!")
            if '__STREAMLIT_URL__' in html:
                print("[ERREUR] Le placeholder __STREAMLIT_URL__ n'a pas été remplacé!")
            
            self.wfile.write(html.encode('utf-8'))
            return
        
        # Servir clerk.browser.js depuis le répertoire courant
        if parsed_path.path == '/clerk.browser.js':
            js_path = Path(__file__).parent / 'clerk.browser.js'
            if js_path.exists():
                try:
                    self.send_response(200)
                    self.send_header('Content-type', 'application/javascript')
                    self.send_header('Cache-Control', 'public, max-age=3600')
                    self.end_headers()
                    with open(js_path, 'rb') as f:
                        self.wfile.write(f.read())
                    return
                except Exception as e:
                    self.send_error(500, f"Error reading file: {e}")
                    return
            else:
                # Si le fichier local n'existe pas, retourner 404
                self.send_error(404, "File not found: clerk.browser.js")
                return
        
        # Route de debug pour voir le HTML généré
        if parsed_path.path == '/debug':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            escaped_key = json.dumps(CLERK_PUBLISHABLE_KEY)
            escaped_url = json.dumps(STREAMLIT_URL)
            html = HTML_TEMPLATE.replace('__CLERK_PUBLISHABLE_KEY__', escaped_key)
            html = html.replace('__STREAMLIT_URL__', escaped_url)
            
            debug_page = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Debug</title></head>
<body>
<h1>Debug - Clerk Auth Server</h1>
<h2>Configuration</h2>
<p><strong>Clé brute:</strong> <code>{CLERK_PUBLISHABLE_KEY}</code></p>
<p><strong>Clé échappée (JSON):</strong> <code>{escaped_key}</code></p>
<p><strong>URL:</strong> <code>{escaped_url}</code></p>
<h2>Section JavaScript (extrait)</h2>
<pre>
"""
            # Extraire la partie JS
            js_start = html.find('const CLERK_PUBLISHABLE_KEY =')
            if js_start > 0:
                js_end = html.find('// Initialiser Clerk', js_start)
                if js_end > js_start:
                    debug_page += html[js_start:js_end]
            debug_page += """
</pre>
<h2>HTML complet</h2>
<textarea style="width:100%;height:500px;font-family:monospace;">""" + html + """</textarea>
</body></html>"""
            self.wfile.write(debug_page.encode('utf-8'))
            return
        
        # Pour toutes les autres requêtes (sauf / et /index.html), retourner 404
        if parsed_path.path not in ['/', '/index.html', '']:
            self.send_error(404, "File not found")
            return
    
    def log_message(self, format, *args):
        """Personnaliser les logs"""
        print(f"[{self.log_date_time_string()}] {format % args}")


def main():
    """Point d'entrée principal"""
    print("=" * 60)
    print("🔐 SERVEUR D'AUTHENTIFICATION CLERK")
    print("=" * 60)
    print(f"📡 Port: {PORT}")
    print(f"🔑 Clé publique Clerk: {CLERK_PUBLISHABLE_KEY[:30]}...")
    print(f"🔑 Longueur de la clé: {len(CLERK_PUBLISHABLE_KEY)} caractères")
    print(f"🎯 URL Streamlit: {STREAMLIT_URL}")
    print(f"🌐 URL du serveur: http://localhost:{PORT}")
    print("=" * 60)
    
    # Vérifier que la clé est valide
    if not CLERK_PUBLISHABLE_KEY or len(CLERK_PUBLISHABLE_KEY) < 10:
        print("\n❌ ERREUR: Clé publique Clerk invalide ou manquante!")
        print("   Vérifiez la variable CLERK_PUBLISHABLE_KEY dans le code ou l'environnement.\n")
        sys.exit(1)
    
    print("\n✅ Serveur démarré!")
    print(f"👉 Ouvrez votre navigateur sur: http://localhost:{PORT}")
    print("💡 Astuce: Si vous voyez des erreurs, ouvrez la console du navigateur (F12)")
    print("\n⚠️  Appuyez sur Ctrl+C pour arrêter le serveur\n")
    
    try:
        with socketserver.TCPServer(("", PORT), ClerkAuthHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 Serveur arrêté par l'utilisateur")
        sys.exit(0)
    except OSError as e:
        if e.errno == 48 or e.errno == 98:  # Address already in use
            print(f"\n❌ Erreur: Le port {PORT} est déjà utilisé")
            print(f"   Utilisez un autre port ou arrêtez le processus qui utilise le port {PORT}\n")
        else:
            print(f"\n❌ Erreur: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
