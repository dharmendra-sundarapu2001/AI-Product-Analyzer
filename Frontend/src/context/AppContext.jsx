import React, { createContext, useContext, useState } from 'react';

const AppContext = createContext();

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};

export const AppProvider = ({ children }) => {
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [analysisHistory, setAnalysisHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const addAnalysisToHistory = (analysis) => {
    setAnalysisHistory(prev => {
      const exists = prev.find(a => a.session_id === analysis.session_id);
      if (exists) {
        return prev.map(a => a.session_id === analysis.session_id ? analysis : a);
      }
      return [analysis, ...prev].slice(0, 10); // Keep only last 10
    });
  };

  const clearError = () => {
    setError(null);
  };

  const value = {
    currentAnalysis,
    setCurrentAnalysis,
    analysisHistory,
    setAnalysisHistory,
    addAnalysisToHistory,
    loading,
    setLoading,
    error,
    setError,
    clearError
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
};

export default AppContext;
