import { useEffect, useState } from 'react';

import {
  login as loginRequest,
  logout as logoutRequest,
  refreshTokens,
  register as registerRequest,
} from '../../services/auth';

import AuthContext from './authContext';


// Share one refresh request if React Strict Mode runs the effect twice.
let refreshPromise = null;

function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = refreshTokens().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [accessToken, setAccessToken] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;

    refreshSession()
      .then((data) => {
        if (isMounted) {
          setUser(data.user);
          setAccessToken(data.access_token);
        }
      })
      .catch(() => {
        if (isMounted) {
          setUser(null);
          setAccessToken(null);
        }
      })
      .finally(() => {
        if (isMounted) {
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, []);

  async function login(credentials) {
    const data = await loginRequest(credentials);

    setUser(data.user);
    setAccessToken(data.access_token);

    return data;
  }

  async function register(userData) {
    const data = await registerRequest(userData);

    setUser(data.user);
    setAccessToken(data.access_token);

    return data;
  }

  async function logout() {
    try {
      await logoutRequest();
    } finally {
      setUser(null);
      setAccessToken(null);
    }
  }

  const value = {
    user,
    accessToken,
    isLoading,
    isAuthenticated: Boolean(accessToken && user),
    login,
    register,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}
