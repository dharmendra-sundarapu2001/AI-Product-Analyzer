import axios from 'axios';

// API service for making requests to the backend
import authService from './auth';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // 30 seconds
});

// Request interceptor to add auth token
apiClient.interceptors.request.use(
  (config) => {
    console.log('🔍 Frontend DEBUG - Request interceptor triggered!');
    console.log('🔍 Frontend DEBUG - Request URL:', config.url);
    console.log('🔍 Frontend DEBUG - Request method:', config.method);
    console.log('🔍 Frontend DEBUG - Full config:', config);
    
    // First, let's check what's in localStorage
    console.log('🔍 Frontend DEBUG - localStorage.length:', localStorage.length);
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      const value = localStorage.getItem(key);
      console.log(`🔍 Frontend DEBUG - localStorage[${key}]:`, value ? `${value.substring(0, 50)}...` : value);
    }
    
    const token = localStorage.getItem('auth_token') || localStorage.getItem('access_token');
    console.log('🔍 Frontend DEBUG - Token from localStorage (auth_token):', localStorage.getItem('auth_token') ? `${localStorage.getItem('auth_token').substring(0, 50)}...` : 'No auth_token found');
    console.log('🔍 Frontend DEBUG - Token from localStorage (access_token):', localStorage.getItem('access_token') ? `${localStorage.getItem('access_token').substring(0, 50)}...` : 'No access_token found');
    console.log('🔍 Frontend DEBUG - Final token used:', token ? `${token.substring(0, 50)}...` : 'No token found');
    console.log('🔍 Frontend DEBUG - LocalStorage keys:', Object.keys(localStorage));
    console.log('🔍 Frontend DEBUG - All localStorage data:', localStorage);
    
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
      console.log('🔍 Frontend DEBUG - Authorization header set to:', config.headers.Authorization);
      console.log('🔍 Frontend DEBUG - Header set successfully:', !!config.headers.Authorization);
    } else {
      console.log('🔍 Frontend DEBUG - No token available, skipping Authorization header');
    }
    
    console.log('🔍 Frontend DEBUG - Final headers before request:', config.headers);
    return config;
  },
  (error) => {
    console.error('🔍 Frontend DEBUG - Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem('auth_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Generic API call function
export const apiCall = async (endpoint, method = 'GET', data = null, headers = {}) => {
  try {
    console.log('🔍 Frontend DEBUG - apiCall started');
    console.log('🔍 Frontend DEBUG - Endpoint:', endpoint);
    console.log('🔍 Frontend DEBUG - Method:', method);
    console.log('🔍 Frontend DEBUG - Data:', data);
    console.log('🔍 Frontend DEBUG - Token in localStorage before request:', localStorage.getItem('auth_token') ? 'EXISTS' : 'MISSING');
    
    const config = {
      method,
      url: endpoint,
      headers: {
        ...headers,
      },
    };

    if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
      config.data = data;
    }

    console.log('🔍 Frontend DEBUG - About to make axios request with config:', config);
    const response = await apiClient(config);
    console.log('🔍 Frontend DEBUG - Response received:', response);
    return response.data;
  } catch (error) {
    console.error(`API Error (${method} ${endpoint}):`, error);
    
    if (error.response) {
      // Server responded with error status
      throw new Error(error.response.data?.detail || error.response.data?.message || `HTTP ${error.response.status}`);
    } else if (error.request) {
      // Request made but no response received
      throw new Error('No response from server. Please check your connection.');
    } else {
      // Something else happened
      throw new Error(error.message || 'An unexpected error occurred');
    }
  }
};

export default apiClient;
