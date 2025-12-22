import { SignIn, SignUp, SignedIn, SignedOut, UserButton, useUser, useAuth, useClerk } from '@clerk/clerk-react'
import { useState, useEffect, useRef } from 'react'
import './App.css'

// URL de l'application Streamlit
const STREAMLIT_URL = import.meta.env.VITE_STREAMLIT_URL || 'http://localhost:8501'

function App() {
  const { isLoaded, user } = useUser()
  const { getToken } = useAuth()
  const { signOut } = useClerk()
  const [showSignUp, setShowSignUp] = useState(false)
  const [redirecting, setRedirecting] = useState(false)
  const hasRedirectedRef = useRef(false)
  const wasSignedOutRef = useRef(false)

  // Détecter si l'utilisateur vient de se déconnecter
  useEffect(() => {
    if (!user && isLoaded) {
      wasSignedOutRef.current = true
      hasRedirectedRef.current = false
      setRedirecting(false)
      // Réinitialiser le paramètre URL pour permettre une nouvelle connexion
      const urlParams = new URLSearchParams(window.location.search)
      if (urlParams.has('from')) {
        urlParams.delete('from')
        window.history.replaceState({}, '', `${window.location.pathname}${urlParams.toString() ? '?' + urlParams.toString() : ''}`)
      }
      // Forcer le nettoyage de l'état de redirection
      setTimeout(() => {
        hasRedirectedRef.current = false
      }, 100)
    } else if (user && isLoaded) {
      // Si l'utilisateur se connecte, réinitialiser le flag de déconnexion
      wasSignedOutRef.current = false
    }
  }, [user, isLoaded])

  // Vérifier si on vient d'une redirection depuis SignIn/SignUp (via Clerk callback)
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search)
    const fromParam = urlParams.get('from')
    
    // Si on vient de SignIn ou SignUp via callback Clerk, réinitialiser le flag de déconnexion
    if (fromParam === 'signin' || fromParam === 'signup') {
      wasSignedOutRef.current = false
      hasRedirectedRef.current = false
    }
  }, [])

  // Redirection automatique UNIQUEMENT après une connexion explicite (via callback Clerk)
  useEffect(() => {
    const redirectToStreamlit = async () => {
      // Ne pas rediriger si :
      // - L'utilisateur n'est pas connecté
      // - On vient juste de se déconnecter
      // - On a déjà redirigé
      // - On est en train de rediriger
      if (!user || !isLoaded || redirecting || hasRedirectedRef.current) {
        return
      }

      // Vérifier si on vient d'une connexion via callback Clerk
      const urlParams = new URLSearchParams(window.location.search)
      const fromParam = urlParams.get('from')
      
      // Ne rediriger automatiquement QUE si on vient d'une connexion explicite (via callback)
      // Si pas de paramètre 'from', c'est une reconnexion automatique ou une visite normale, ne pas rediriger
      if (fromParam !== 'signin' && fromParam !== 'signup') {
        // Si on vient de se déconnecter, ne pas rediriger
        if (wasSignedOutRef.current) {
          return
        }
        // Sinon, ne pas rediriger automatiquement (l'utilisateur doit cliquer sur le bouton)
        return
      }

      try {
        setRedirecting(true)
        hasRedirectedRef.current = true
        wasSignedOutRef.current = false // Réinitialiser le flag
        // Obtenir le token de session Clerk
        const token = await getToken()
        
        if (token) {
          // Rediriger vers Streamlit avec le token en paramètre
          const redirectUrl = `${STREAMLIT_URL}?token=${encodeURIComponent(token)}`
          window.location.href = redirectUrl
        }
      } catch (error) {
        console.error('Erreur lors de la récupération du token:', error)
        setRedirecting(false)
        hasRedirectedRef.current = false
      }
    }

    redirectToStreamlit()
  }, [user, isLoaded, redirecting, getToken])

  // Fonction pour gérer la redirection manuelle après connexion
  const handleRedirectToStreamlit = async () => {
    if (redirecting || hasRedirectedRef.current) return
    
    try {
      setRedirecting(true)
      wasSignedOutRef.current = false // Réinitialiser le flag de déconnexion
      const token = await getToken()
      
      if (token) {
        const redirectUrl = `${STREAMLIT_URL}?token=${encodeURIComponent(token)}`
        window.location.href = redirectUrl
      }
    } catch (error) {
      console.error('Erreur lors de la récupération du token:', error)
      setRedirecting(false)
    }
  }

  // Fonction pour se déconnecter et permettre la connexion avec un autre compte
  const handleSignOutAndSwitchAccount = async () => {
    try {
      await signOut()
      wasSignedOutRef.current = true
      hasRedirectedRef.current = false
      setRedirecting(false)
      // Nettoyer l'URL
      window.history.replaceState({}, '', window.location.pathname)
    } catch (error) {
      console.error('Erreur lors de la déconnexion:', error)
    }
  }

  return (
    <div className="App">
      <header className="App-header">
        <h1>Water Quality Management System</h1>
        <p style={{ 
          margin: '0.5rem 0 0 0', 
          fontSize: '1.1rem', 
          opacity: 0.9,
          fontWeight: 400 
        }}>
          Système de Gestion de la Qualité de l'Eau
        </p>
        <SignedIn>
          <div className="user-section">
            <UserButton 
              afterSignOutUrl={`${window.location.origin}${window.location.pathname}`}
              appearance={{
                elements: {
                  userButtonPopoverCard: 'user-button-popover',
                  userButtonPopoverActions: 'user-button-actions',
                }
              }}
            />
            <div className="user-info">
              <h2>Bienvenue, {user?.firstName || user?.primaryEmailAddress?.emailAddress}!</h2>
              {redirecting ? (
                <p>Redirection vers l'application Streamlit...</p>
              ) : (
                <>
                  <p>Vous êtes connecté avec succès</p>
                  <div style={{ 
                    display: 'flex', 
                    gap: '1rem', 
                    marginTop: '1rem',
                    flexWrap: 'wrap',
                    justifyContent: 'center'
                  }}>
                    <button 
                      onClick={handleRedirectToStreamlit}
                      style={{
                        padding: '0.75rem 1.5rem',
                        background: 'rgba(255, 255, 255, 0.2)',
                        border: '2px solid white',
                        color: 'white',
                        borderRadius: '8px',
                        cursor: 'pointer',
                        fontSize: '1rem',
                        fontWeight: 600,
                        transition: 'all 0.3s ease'
                      }}
                      onMouseEnter={(e) => {
                        e.target.style.background = 'rgba(255, 255, 255, 0.3)'
                        e.target.style.transform = 'translateY(-2px)'
                      }}
                      onMouseLeave={(e) => {
                        e.target.style.background = 'rgba(255, 255, 255, 0.2)'
                        e.target.style.transform = 'translateY(0)'
                      }}
                    >
                      Accéder à l'application Streamlit →
                    </button>
                    <button 
                      onClick={handleSignOutAndSwitchAccount}
                      style={{
                        padding: '0.75rem 1.5rem',
                        background: 'transparent',
                        border: '2px solid rgba(255, 255, 255, 0.5)',
                        color: 'white',
                        borderRadius: '8px',
                        cursor: 'pointer',
                        fontSize: '0.95rem',
                        fontWeight: 600,
                        transition: 'all 0.3s ease'
                      }}
                      onMouseEnter={(e) => {
                        e.target.style.background = 'rgba(255, 255, 255, 0.15)'
                        e.target.style.borderColor = 'white'
                        e.target.style.transform = 'translateY(-2px)'
                      }}
                      onMouseLeave={(e) => {
                        e.target.style.background = 'transparent'
                        e.target.style.borderColor = 'rgba(255, 255, 255, 0.5)'
                        e.target.style.transform = 'translateY(0)'
                      }}
                    >
                      🔄 Changer de compte
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </SignedIn>
        <SignedOut>
          {wasSignedOutRef.current && (
            <div style={{
              maxWidth: '500px',
              margin: '1.5rem auto',
              padding: '1rem 1.5rem',
              background: 'rgba(255, 255, 255, 0.15)',
              backdropFilter: 'blur(10px)',
              borderRadius: '12px',
              border: '1px solid rgba(255, 255, 255, 0.2)',
              color: 'white',
              textAlign: 'center',
              position: 'relative',
              zIndex: 1
            }}>
              <p style={{ margin: 0, fontSize: '0.95rem', opacity: 0.95 }}>
                👋 Vous êtes déconnecté. Vous pouvez vous connecter avec un autre compte ci-dessous.
              </p>
            </div>
          )}
          <div className="auth-section">
            <div className="auth-tabs">
              <div className="auth-toggle">
                <button 
                  onClick={() => setShowSignUp(false)}
                  className={!showSignUp ? 'active' : ''}
                  type="button"
                >
                  Connexion
                </button>
                <button 
                  onClick={() => setShowSignUp(true)}
                  className={showSignUp ? 'active' : ''}
                  type="button"
                >
                  Inscription
                </button>
              </div>
              <div style={{ padding: '2rem' }}>
                {showSignUp ? (
                  <SignUp 
                    routing="hash"
                    afterSignUpUrl={`${window.location.origin}${window.location.pathname}?from=signup`}
                    fallbackRedirectUrl={`${window.location.origin}${window.location.pathname}?from=signup`}
                    appearance={{
                      elements: {
                        formButtonPrimary: 'cl-formButtonPrimary',
                        formFieldInput: 'cl-formFieldInput',
                      }
                    }}
                  />
                ) : (
                  <SignIn 
                    routing="hash"
                    afterSignInUrl={`${window.location.origin}${window.location.pathname}?from=signin`}
                    fallbackRedirectUrl={`${window.location.origin}${window.location.pathname}?from=signin`}
                    forceRedirectUrl={`${window.location.origin}${window.location.pathname}?from=signin`}
                    appearance={{
                      elements: {
                        formButtonPrimary: 'cl-formButtonPrimary',
                        formFieldInput: 'cl-formFieldInput',
                      }
                    }}
                  />
                )}
              </div>
            </div>
          </div>
        </SignedOut>
      </header>

      {redirecting && (
        <main className="main-content">
          <div className="redirecting-message">
            <div className="spinner"></div>
            <p>Redirection vers l'application Streamlit...</p>
          </div>
        </main>
      )}
    </div>
  )
}

export default App
