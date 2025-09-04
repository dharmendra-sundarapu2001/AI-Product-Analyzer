// Google Auth service
const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID;
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

console.log('🔧 Google Client ID:', GOOGLE_CLIENT_ID);
console.log('🔧 API Base URL:', API_BASE_URL);

// Handle credential response from Google
async function handleCredentialResponse(response) {
  try {
    console.log('🔐 Processing Google authentication response');
    console.log('📝 Raw credential response:', response);
    
    // Decode the Google JWT token to extract user info
    const credential = response.credential;
    const payload = JSON.parse(atob(credential.split('.')[1]));
    
    const user = {
      sub: payload.sub,
      email: payload.email,
      name: payload.name,
      picture: payload.picture,
      given_name: payload.given_name,
      family_name: payload.family_name
    };

    console.log('👤 User data extracted from Google token:', user);

    // Send to backend for authentication
    console.log('📡 Sending authentication request to backend...');
    const authResponse = await fetch(`${API_BASE_URL}/auth/google-login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        credential: credential,
        user_info: user
      }),
    });

    console.log('📡 Backend response status:', authResponse.status);

    if (!authResponse.ok) {
      const errorData = await authResponse.json();
      console.error('❌ Backend authentication failed:', errorData);
      throw new Error(errorData.detail || 'Authentication failed');
    }

    const authData = await authResponse.json();
    console.log('✅ Backend authentication successful:', authData);

    // Store user data and token
    localStorage.setItem('user', JSON.stringify(authData.user));
    localStorage.setItem('auth_token', authData.access_token);

    console.log('💾 User data stored in localStorage');

    // Trigger custom event for other components to listen
    window.dispatchEvent(new CustomEvent('user-signed-in', { detail: authData.user }));
    
    // Redirect to dashboard
    console.log('🔄 Redirecting to dashboard...');
    window.location.href = '/dashboard';
  } catch (error) {
    console.error('❌ Error handling Google credential response:', error);
    alert(`Authentication failed: ${error.message}`);
  }
}

export const authService = {
  // Initialize Google Auth
  initGoogleAuth: () => {
    return new Promise((resolve, reject) => {
      if (typeof window.google === 'undefined') {
        const script = document.createElement('script');
        script.src = 'https://accounts.google.com/gsi/client';
        script.onload = () => {
          console.log('🔧 Google script loaded, initializing with client ID:', GOOGLE_CLIENT_ID);
          window.google.accounts.id.initialize({
            client_id: GOOGLE_CLIENT_ID,
            callback: handleCredentialResponse,
            use_fedcm_for_prompt: false, // Disable FedCM to avoid localhost issues
            auto_select: false,
            cancel_on_tap_outside: false
          });
          resolve();
        };
        script.onerror = reject;
        document.head.appendChild(script);
      } else {
        console.log('🔧 Google script already loaded, reinitializing...');
        window.google.accounts.id.initialize({
          client_id: GOOGLE_CLIENT_ID,
          callback: handleCredentialResponse,
          use_fedcm_for_prompt: false,
          auto_select: false,
          cancel_on_tap_outside: false
        });
        resolve();
      }
    });
  },

  // Handle Google sign-in
  signInWithGoogle: () => {
    return new Promise((resolve, reject) => {
      try {
        console.log('� Initiating Google sign-in...');
        // First try One Tap
        window.google.accounts.id.prompt((notification) => {
          console.log('🔔 One Tap notification:', notification);
          if (notification.isSkippedMoment() || notification.isNotDisplayed()) {
            console.log('One Tap was skipped or not displayed, showing manual button');
            // Fallback to manual sign-in button
            const buttonElement = document.getElementById('google-signin-button');
            if (buttonElement) {
              window.google.accounts.id.renderButton(buttonElement, {
                theme: 'outline', 
                size: 'large',
                type: 'standard',
                text: 'signin_with'
              });
              console.log('✅ Manual sign-in button rendered');
            } else {
              console.warn('⚠️ google-signin-button element not found in DOM');
            }
          }
          resolve();
        });
      } catch (error) {
        console.error('❌ Error in signInWithGoogle:', error);
        reject(error);
      }
    });
  },

  // Manual button click handler (call this when user clicks a custom button)
  triggerGoogleSignIn: () => {
    return new Promise((resolve, reject) => {
      try {
        console.log('🖱️ Manual Google sign-in triggered');
        // Create a temporary button and click it programmatically
        const tempDiv = document.createElement('div');
        tempDiv.style.display = 'none';
        document.body.appendChild(tempDiv);
        
        window.google.accounts.id.renderButton(tempDiv, {
          theme: 'outline',
          size: 'large'
        });
        
        // Find and click the Google button
        setTimeout(() => {
          const googleButton = tempDiv.querySelector('div[role="button"]');
          if (googleButton) {
            googleButton.click();
            console.log('✅ Google button clicked programmatically');
            resolve();
          } else {
            console.error('❌ Could not find Google sign-in button');
            reject(new Error('Could not create Google sign-in button'));
          }
          document.body.removeChild(tempDiv);
        }, 100);
      } catch (error) {
        console.error('❌ Error in triggerGoogleSignIn:', error);
        reject(error);
      }
    });
  },

  // Handle Google response (for AuthPage component)
  handleGoogleResponse: async (response) => {
    try {
      console.log('🔐 Processing Google authentication response in AuthPage');
      
      // Decode the Google JWT token to extract user info
      const credential = response.credential;
      const payload = JSON.parse(atob(credential.split('.')[1]));
      
      const user = {
        sub: payload.sub,
        email: payload.email,
        name: payload.name,
        picture: payload.picture,
        given_name: payload.given_name,
        family_name: payload.family_name
      };

      console.log('👤 User data extracted from Google token:', user);

      // Send to backend for authentication
      console.log('📡 Sending authentication request to backend...');
      const authResponse = await fetch(`${API_BASE_URL}/auth/google-login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          credential: credential,
          user_info: user
        }),
      });

      if (!authResponse.ok) {
        const errorData = await authResponse.json();
        console.error('❌ Backend authentication failed:', errorData);
        throw new Error(errorData.detail || 'Authentication failed');
      }

      const authData = await authResponse.json();
      console.log('✅ Backend authentication successful:', authData);

      return {
        success: true,
        user: authData.user,
        access_token: authData.access_token
      };
    } catch (error) {
      console.error('❌ Error handling Google response:', error);
      return {
        success: false,
        error: error.message
      };
    }
  },

  // Get current user from localStorage
  getCurrentUser: () => {
    try {
      const userStr = localStorage.getItem('user');
      return userStr ? JSON.parse(userStr) : null;
    } catch (error) {
      console.error('Error parsing user from localStorage:', error);
      localStorage.removeItem('user'); // Clear corrupted data
      return null;
    }
  },

  // Sign out
  signOut: async () => {
    try {
      console.log('🚪 Starting logout process');
      
      // Call backend logout endpoint
      const token = localStorage.getItem('auth_token');
      if (token) {
        try {
          await fetch(`${API_BASE_URL}/auth/logout`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${token}`
            }
          });
          console.log('✅ Backend logout completed');
        } catch (backendError) {
          console.warn('⚠️ Backend logout failed:', backendError);
          // Continue with local cleanup even if backend fails
        }
      }

      // Clear local storage
      localStorage.removeItem('user');
      localStorage.removeItem('auth_token');
      
      // Disable Google auto-select
      if (window.google) {
        try {
          window.google.accounts.id.disableAutoSelect();
          console.log('✅ Google auto-select disabled');
        } catch (googleError) {
          console.warn('⚠️ Google disableAutoSelect failed:', googleError);
        }
      }
      
      console.log('✅ Logout completed');
      
      // Trigger custom event for other components to listen
      window.dispatchEvent(new CustomEvent('user-signed-out'));
      
      // Redirect to home page
      window.location.href = '/';
    } catch (error) {
      console.error('❌ Logout error:', error);
      // Clear local storage even if other operations fail
      localStorage.removeItem('user');
      localStorage.removeItem('auth_token');
      window.dispatchEvent(new CustomEvent('user-signed-out'));
      window.location.href = '/';
    }
  },

  // Check if user is authenticated
  isAuthenticated: () => {
    const user = authService.getCurrentUser();
    const token = localStorage.getItem('auth_token');
    return !!(user && token);
  },

  // Get auth token
  getAuthToken: () => {
    return localStorage.getItem('auth_token');
  },

  // Clear all auth data (useful for error recovery)
  clearAuthData: () => {
    localStorage.removeItem('user');
    localStorage.removeItem('auth_token');
    window.dispatchEvent(new CustomEvent('auth-cleared'));
  }
};

export default authService;
