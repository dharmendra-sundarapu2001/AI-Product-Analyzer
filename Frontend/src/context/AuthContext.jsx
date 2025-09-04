import React, { createContext, useContext, useState, useEffect } from 'react';
import { authService } from '../services/auth';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check if user is already logged in
    const storedUser = localStorage.getItem('user');
    const storedToken = localStorage.getItem('access_token');
    
    if (storedUser && storedToken) {
      try {
        const parsedUser = JSON.parse(storedUser);
        setUser(parsedUser);
        console.log('✅ User restored from localStorage:', parsedUser.email);
      } catch (error) {
        console.error('❌ Error parsing stored user data:', error);
        localStorage.removeItem('user');
        localStorage.removeItem('access_token');
      }
    }
    
    setLoading(false);

    // Listen for sign-in events
    const handleUserSignIn = (event) => {
      setUser(event.detail);
    };

    window.addEventListener('user-signed-in', handleUserSignIn);

    return () => {
      window.removeEventListener('user-signed-in', handleUserSignIn);
    };
  }, []);

  const handleAuthSuccess = (userData) => {
    setUser(userData);
    console.log('✅ User authenticated successfully:', userData.email);
  };

  const signOut = () => {
    localStorage.removeItem('user');
    localStorage.removeItem('access_token');
    setUser(null);
    console.log('🚪 User signed out');
  };

  const value = {
    user,
    loading,
    signOut,
    handleAuthSuccess,
    isAuthenticated: !!user
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
